# uses-cert: stamp-file GOLD 295D-5A94-A5A2-B2A9
"""Build check step that stops the check when the rules changed.

The rules are read the same way as by certify: the --rules option, then
USES_RULES_PATH, the project configuration and the fetched cache.
"""
import sys
from pathlib import Path

from . import certificate, config, rules, rules_check
from .constants import EXIT_FAILED, EXIT_RULES_CHANGED


# uses-cert: stamp GOLD F508-0BE0-6823-AEA9
def build_check(path, args, check):
    """Exit code of the build check: the rules must be the ones that
    issued the certificate, then the sources are checked by check(path,
    args)."""
    stale = gate(path, args.rules, args.config)
    return check(path, args) if stale is None else stale


# uses-cert: stamp GOLD 3D93-B716-9E29-CF42
def gate(path, rules_option=None, config_file=None):
    """None when the rules match the certificate, else the exit code.

    A missing certificate is not compared here: the check reports it."""
    if not Path(path).is_file():
        return None
    data = certificate.read(path)
    root = certificate.sources_root(path, data)
    try:
        current, location = _current_rules(root, rules_option, config_file)
    except rules.RulesError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_FAILED
    if not rules_check.matches(data, current):
        print(rules_check.changed_message(data, current, location))
        return EXIT_RULES_CHANGED
    if not data["rules"]["digest"]:
        print(f"note: {rules_check.legacy_note(data)}")
    return None


# uses-cert: stamp GOLD 4A7E-80BA-9A5F-F27E
def _current_rules(root, rules_option, config_file):
    """(digest of the rules found now, their folder)."""
    project = config.load(root, config_file)
    location = rules.resolve_path(rules_option or project.rules_path)
    return rules.load(location, project).digest, location
