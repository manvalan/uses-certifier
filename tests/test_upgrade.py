import json
import shutil
from datetime import date
from types import SimpleNamespace

from uses_certifier import rules_cache, upgrade
from uses_certifier.cli import main
from uses_certifier.constants import (EXIT_FAILED, EXIT_OK,
                                      EXIT_RULES_CHANGED)

from conftest import RULES

CODE = '''
def add(a, b):
    """Sum."""
    return a + b


def double(a):
    """Twice a."""
    return a + a
'''
CERTIFICATE = "certification/uses-certificate.json"


def certified(project):
    """A project with a certificate issued with the test rules."""
    root = project({"m.py": CODE})
    assert main(["certify", str(root), "--certificate"]) == EXIT_OK
    return root


def snapshot(root):
    """Every file of the project with its content."""
    return {p.relative_to(root): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file()}


def stricter_rules(folder):
    """The test rules with a lower parameter limit, copied into folder."""
    copy = folder / "stricter"
    shutil.copytree(RULES, copy)
    sample = copy / "rules" / "sample.yaml"
    text = sample.read_text(encoding="utf-8")
    sample.write_text(text.replace(
        'metric: parameter_count, operator: "<=", threshold: 2',
        'metric: parameter_count, operator: "<=", threshold: 1'),
        encoding="utf-8")
    return copy


def test_upgrade_checks_and_writes_nothing(project, capsys, monkeypatch):
    root = certified(project)
    monkeypatch.setattr(rules_cache, "fetch", None)
    before = snapshot(root)
    assert main(["upgrade", str(root), "--skip-install"]) == EXIT_OK
    out = capsys.readouterr().out
    assert "not from the cache" in out
    assert "Certification check OK" in out
    assert "No element is on a grace period." in out
    assert upgrade.NOTHING_WRITTEN in out
    assert snapshot(root) == before


def test_upgrade_previews_new_rules(project, tmp_path_factory, capsys):
    root = certified(project)
    before = snapshot(root)
    stricter = stricter_rules(tmp_path_factory.mktemp("rules"))
    code = main(["upgrade", str(root), "--skip-install", "--min-level",
                 "gold", "--rules", str(stricter)])
    out = capsys.readouterr().out
    assert code == EXIT_RULES_CHANGED
    assert "rules changed since certification" in out
    assert "With the new rules the project would reach" in out
    assert "BELOW_LEVEL  m.py" in out
    assert "uses-certifier certify" in out
    assert snapshot(root) == before


def test_upgrade_fetches_the_rules_cache(project, capsys, monkeypatch):
    root = certified(project)
    monkeypatch.delenv("USES_RULES_PATH")
    monkeypatch.setattr(rules_cache, "fetch", lambda ref: RULES)
    monkeypatch.setattr(rules_cache, "cached", lambda: RULES)
    assert main(["upgrade", str(root), "--skip-install"]) == EXIT_OK
    assert f"Rules updated in {RULES}" in capsys.readouterr().out


def test_upgrade_summarises_recorded_grace(project, capsys):
    root = certified(project)
    path = root / CERTIFICATE
    data = json.loads(path.read_text(encoding="utf-8"))
    data["deprecated"] = [{"path": "m.py", "kind": "function",
                           "name": "add", "rule": "T-002",
                           "until": "2999-03-01"}]
    path.write_text(json.dumps(data), encoding="utf-8")
    main(["upgrade", str(root), "--skip-install"])
    out = capsys.readouterr().out
    assert "DEPRECATED 1 element(s) keep their level under T-002" in out


def test_install_restarts_with_the_new_version(monkeypatch, capsys):
    commands = []
    monkeypatch.setattr(upgrade, "_exit_code_of",
                        lambda words: commands.append(words) or EXIT_OK)
    assert main(["upgrade", "proj", "--ref", "v2",
                 "--min-level", "gold"]) == EXIT_OK
    first, second, restart = commands
    assert "--force-reinstall" in first and "--no-deps" in first
    assert first[-1] == second[-1] == upgrade.PACKAGE_SOURCE
    assert restart[-1] == "--skip-install"
    assert restart[restart.index("upgrade") + 1:-1] == [
        "proj", "--ref", "v2", "--min-level", "gold"]


def test_install_failure_stops_before_restart(monkeypatch, capsys):
    commands = []
    monkeypatch.setattr(upgrade, "_exit_code_of",
                        lambda words: commands.append(words) or EXIT_FAILED)
    assert main(["upgrade", ".", "--source", "./local"]) == EXIT_FAILED
    assert len(commands) == 1 and commands[0][-1] == "./local"
    assert "pip could not install" in capsys.readouterr().err


def test_forwarded_skips_missing_options():
    args = SimpleNamespace(path=".", ref="main", rules=None,
                           key_file="k.key")
    assert upgrade.forwarded(args) == [".", "--ref", "main",
                                       "--key-file", "k.key"]


def test_summary_groups_by_rule_and_deadline():
    entry = {"path": "a.py", "name": "A", "rule": "R-1",
             "until": "2027-03-01"}
    lines = upgrade.summary([entry, dict(entry, name="B")],
                            date(2027, 2, 28))
    assert lines == ["DEPRECATED 2 element(s) keep their level under R-1 "
                     "with the old threshold until 2027-03-01: fix them "
                     "before then"]


def test_summary_after_the_deadline():
    entry = {"path": "a.py", "name": "A", "rule": "R-1",
             "until": "2027-03-01"}
    (line,) = upgrade.summary([entry], date(2027, 3, 1))
    assert "grace period ended on 2027-03-01" in line


def test_deprecation_line_matches_check():
    entry = {"path": "src/a.py", "name": "Klass", "rule": "CTF-008",
             "until": "2027-03-01"}
    assert upgrade.deprecation_line(entry) == (
        "note: DEPRECATED src/a.py:Klass (CTF-008): must be fixed by "
        "2027-03-01")
