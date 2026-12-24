# uses-cert: stamp-file GOLD 02E0-1F7C-A7F7-A3B5
"""Upgrade of the certifier for projects that already use it.

`uses-certifier upgrade` installs the latest certifier, refreshes the
cached rules, runs the build check of a project and summarises the
elements that keep their level on an old threshold until a deadline
(the rule transitions of uses-rules, "Stricter rules and grace
periods").

It never writes the certificate, the stamps, the sources or
certification/authorizations.yaml: recertifying is a separate step, and
only a person may authorize code that does not pass.
"""
import os
import subprocess
import sys
from collections import namedtuple
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

from . import certificate, config, rules, rules_cache, rules_gate
from .constants import EXIT_FAILED, EXIT_OK, EXIT_RULES_CHANGED

# Level of the recertify hint when neither --min-level nor the project
# names one (the default of init and guide).
DEFAULT_LEVEL = "silver"
PACKAGE_SOURCE = "git+https://github.com/manvalan/uses-certifier"
DEPRECATED_KEY = "deprecated"
# pip keeps a git install whose version number did not change, even with
# --upgrade: the package is reinstalled alone, then its dependencies are
# completed.
PIP_INSTALLS = (("--upgrade", "--force-reinstall", "--no-deps"), ())
# Options passed on to the restarted command, with their attribute.
FORWARDED = (("--ref", "ref"), ("--rules", "rules"),
             ("--config", "config"), ("--key-file", "key_file"),
             ("--authorizations", "authorizations"),
             ("--min-level", "min_level"), ("--compiled", "compiled"))

# The commands of the CLI that upgrade runs: check(path, args) returns
# the exit code of the build check, certify(args) returns (project,
# certification) without writing anything.
Commands = namedtuple("Commands", "check certify")


# uses-cert: stamp GOLD 6475-D30E-5D36-3376
def add_command(sub, check_options, commands):
    """Add the upgrade command to the CLI subcommands, with the options
    of check (check_options) and the CLI commands it runs."""
    cmd = sub.add_parser(
        "upgrade", help="install the latest certifier and rules, then "
                        "check the project (writes no certificate, stamp, "
                        "source or authorization)")
    cmd.add_argument("path", nargs="?", default=".", help="project root")
    cmd.add_argument("--source", default=PACKAGE_SOURCE,
                     help="what pip installs (default: "
                          f"{PACKAGE_SOURCE}; add @tag to pin a release)")
    cmd.add_argument("--ref", default="main",
                     help="uses-rules branch, tag or commit to fetch")
    cmd.add_argument("--skip-install", action="store_true",
                     help="keep the installed certifier, only update the "
                          "rules and check")
    check_options(cmd)
    cmd.set_defaults(certificate=None,
                     handler=partial(upgrade_and_check, commands=commands))


# uses-cert: stamp GOLD D0C9-6881-553B-0FE3
def upgrade_and_check(args, commands):
    """Upgrade the certifier and the rules, then check the project.

    The exit code is the one of the build check."""
    if not args.skip_install:
        return _install_and_restart(args)
    _refresh_rules(args)
    path = _certificate_path(args)
    _step(f"Checking {path}")
    code = rules_gate.build_check(path, args, commands.check)
    if code == EXIT_RULES_CHANGED:
        entries = _preview(commands.certify(args), args, path)
    else:
        entries = _recorded(path)
    for line in summary(entries, today_utc()):
        print(line)
    print(NOTHING_WRITTEN)
    return code


# uses-cert: stamp GOLD A9B4-9087-A1FD-0F46
def _install_and_restart(args):
    """Install the latest certifier, then run upgrade again with it: the
    running process still holds the old code."""
    _step(f"Installing the certifier from {args.source}")
    for options in PIP_INSTALLS:
        pip = [sys.executable, "-m", "pip", "install", *options, args.source]
        if _exit_code_of(pip) != EXIT_OK:
            print("error: pip could not install the certifier",
                  file=sys.stderr)
            return EXIT_FAILED
    _step("Restarting with the installed certifier")
    return _exit_code_of([sys.executable, "-m", "uses_certifier", "upgrade",
                 *forwarded(args), "--skip-install"])


# uses-cert: stamp GOLD 709E-6721-2A8A-3CEA
def forwarded(args):
    """Command line words that repeat the options given to upgrade."""
    words = [str(args.path)]
    for option, name in FORWARDED:
        value = getattr(args, name, None)
        if value is not None:
            words += [option, str(value)]
    return words


# uses-cert: stamp GOLD EB25-F1EF-BB09-82A8
def _exit_code_of(command):
    """Run a command in the terminal; its exit code."""
    return subprocess.run(command, check=False).returncode


# uses-cert: stamp GOLD 731C-B6C0-0FC4-AF2B
def _refresh_rules(args):
    """Update the cached rules, unless the project reads another clone."""
    project = config.load(Path(args.path), args.config)
    chosen = (args.rules or os.environ.get(rules.ENV_VAR)
              or project.rules_path)
    if chosen:
        _step(f"Rules read from {chosen}, not from the cache: update that "
              "clone yourself (git pull)")
        return
    _step(f"Rules updated in {rules_cache.fetch(args.ref)}")


# uses-cert: stamp GOLD 697F-4D66-C3D3-6313
def _certificate_path(args):
    """The project's certificate."""
    root = Path(args.path)
    return config.load(root, args.config).certificate_path(root)


# uses-cert: stamp GOLD 2B40-73D8-F96A-31C4
def _preview(certified, args, path):
    """The check stopped because the rules changed: show what a
    certification with the new rules would give, without writing it.
    Returns the elements it would put on a grace period."""
    project, cert = certified
    wanted = args.min_level or project.min_level or DEFAULT_LEVEL
    _report_level(cert, wanted)
    entries = _report_grace(cert, path)
    print(RECERTIFY.format(path=args.path, level=wanted))
    return entries


# uses-cert: stamp GOLD 5864-C0F3-910E-3F80
def _report_level(cert, wanted):
    """Level the project would reach, and the files below the wanted
    one."""
    label = cert.ladder.label
    _step(f"With the new rules the project would reach {label(cert.level)}")
    for module in below(cert, wanted):
        print(f"BELOW_LEVEL  {module.path}: {label(module.level)}")


# uses-cert: stamp GOLD B34B-25B0-6739-68C8
def below(cert, wanted):
    """Source files of a certification below the wanted level."""
    order = cert.ladder.order
    return [m for m in cert.modules if order(m.level) > order(wanted)]


# uses-cert: stamp GOLD 097D-AA57-24B0-8D61
def _recorded(path):
    """Grace periods recorded in the certificate, if there is one."""
    if not Path(path).is_file():
        return []
    return certificate.read(path).get(DEPRECATED_KEY, [])


# uses-cert: stamp GOLD 5564-921B-9E7D-BB97
def _report_grace(cert, path):
    """Print, as check does, the grace periods a certificate built now
    would record; return them."""
    entries = certificate.build_for(cert, path).get(DEPRECATED_KEY, [])
    for entry in entries:
        print(deprecation_line(entry))
    return entries


# uses-cert: stamp GOLD 9FC9-ECF2-B2C2-7DD3
def deprecation_line(entry):
    """The line check prints for an element on a grace period."""
    return (f"note: DEPRECATED {entry['path']}:{entry['name']} "
            f"({entry['rule']}): must be fixed by {entry['until']}")


# uses-cert: stamp GOLD C194-7889-6848-A680
def summary(entries, today):
    """Lines that count the elements on a grace period, by rule and
    deadline (today is a date, in UTC)."""
    groups = {}
    for entry in entries:
        key = (entry["rule"], entry["until"])
        groups[key] = groups.get(key, 0) + 1
    if not groups:
        return ["No element is on a grace period."]
    return [_group_line(group, count, today)
            for group, count in sorted(groups.items())]


# uses-cert: stamp GOLD 352E-C1F8-8EAF-536A
def _group_line(group, count, today):
    """One summary line: a (rule, deadline) group and how many elements
    it has."""
    rule, until = group
    if today.isoformat() >= until:
        return (f"{count} element(s) of {rule}: grace period ended on "
                f"{until}; check fails until they are fixed (a person may "
                "authorize them)")
    return (f"DEPRECATED {count} element(s) keep their level under {rule} "
            f"with the old threshold until {until}: fix them before then")


# uses-cert: stamp GOLD 3058-8A9D-204D-C7DA
def today_utc():
    """Today's date in UTC, the time zone of the grace deadlines."""
    return datetime.now(timezone.utc).date()


# uses-cert: stamp GOLD 0153-1EBA-E9F3-F44C
def _step(text):
    """Announce a step of the upgrade."""
    print(f"==> {text}")


RECERTIFY = """\
The rules changed: recertify, then check again:
  uses-certifier certify {path} --certificate --min-level {level}
  uses-certifier stamp {path}    (only if the project keeps stamps)
  uses-certifier check"""

NOTHING_WRITTEN = ("Upgrade wrote no certificate, stamp, source or "
                   "authorization.")
