"""Grace periods of stricter or new rules (transition in uses-rules).

The fixture rules allow two parameters (T-002). The stricter rules allow
one, with a grace period for code that was Gold and has not changed.
"""
import json
import shutil
from datetime import date

import pytest

from uses_certifier import rules, transition
from uses_certifier.cli import main
from uses_certifier.config import CERTIFICATE as CERT
from uses_certifier.config import ProjectConfig
from uses_certifier.model import Entity, Rule

from conftest import RULES

TWO = 'def add(a, b):\n    """Sum."""\n    return a + b\n'
ONE = 'def twice(a):\n    """Double."""\n    return a + a\n'
BRANCHY = ('def pick(a, b):\n    """Pick."""\n    if a:\n        return 1\n'
           '    if b:\n        return 2\n    return a or b\n')
UNTIL = "2999-01-01"
STRICTER = ("threshold: 1, transition: {previous_threshold: 2, "
            f"until: '{UNTIL}', decided_by: Ann}},")


def _rules_folder(tmp_path_factory, old, new):
    """A copy of the fixture rules with one piece of text replaced."""
    root = tmp_path_factory.mktemp("rules")
    shutil.copytree(RULES, root, dirs_exist_ok=True)
    sample = root / "rules" / "sample.yaml"
    sample.write_text(sample.read_text().replace(old, new, 1))
    return root


@pytest.fixture
def stricter(tmp_path_factory):
    """Rules where T-002 allows one parameter, with a grace period."""
    return _rules_folder(tmp_path_factory, "threshold: 2,", STRICTER)


def _certify(root, rules_root):
    """Certify root with the given rules; (exit code, certificate)."""
    path = root / CERT
    code = main(["certify", str(root), "--rules", str(rules_root),
                 "--certificate", str(path), "--min-level", "gold"])
    data = json.loads(path.read_text()) if path.is_file() else None
    return code, data


def _gold_then_stricter(project, stricter, files):
    """Certify files with the fixture rules, then with the stricter ones."""
    root = project(files)
    _certify(root, RULES)
    return root, _certify(root, stricter)


def test_unchanged_gold_code_keeps_its_level(project, stricter):
    _, (code, data) = _gold_then_stricter(project, stricter,
                                          {"a.py": TWO})

    assert code == 0 and data["level"] == "gold"
    assert data["deprecated"] == [{"path": "a.py", "kind": "function",
                                   "name": "add", "rule": "T-002",
                                   "until": UNTIL}]


def test_deprecated_violation_is_reported(project, stricter, capsys):
    root, _ = _gold_then_stricter(project, stricter, {"a.py": TWO})
    capsys.readouterr()

    main(["certify", str(root), "--rules", str(stricter)])

    assert f"[DEPRECATED, fix by {UNTIL}]" in capsys.readouterr().out


def test_changed_code_meets_the_new_threshold(project, stricter):
    root = project({"a.py": TWO})
    _certify(root, RULES)
    (root / "a.py").write_text(TWO.replace("a + b", "b + a"))

    code, data = _certify(root, stricter)

    assert code == 1 and "deprecated" not in data


def test_new_code_meets_the_new_threshold(project, stricter):
    root = project({"a.py": ONE})
    _certify(root, RULES)
    (root / "b.py").write_text(TWO)

    code, _ = _certify(root, stricter)

    assert code == 1


def test_code_below_gold_gets_no_grace(project, stricter):
    root = project({"a.py": BRANCHY})
    first, _ = _certify(root, RULES)

    code, data = _certify(root, stricter)

    assert first == 1 and code == 1
    assert "deprecated" not in data


def test_check_passes_and_notes_open_grace(project, stricter, capsys,
                                           monkeypatch):
    root, _ = _gold_then_stricter(project, stricter, {"a.py": TWO})
    monkeypatch.setenv(rules.ENV_VAR, str(stricter))
    capsys.readouterr()

    code = main(["check", str(root / CERT)])

    out = capsys.readouterr().out
    assert code == 0
    assert f"DEPRECATED a.py:add (T-002): must be fixed by {UNTIL}" in out


def test_check_fails_once_the_grace_period_is_over(project, stricter,
                                                   capsys, monkeypatch):
    root, _ = _gold_then_stricter(project, stricter, {"a.py": TWO})
    monkeypatch.setenv(rules.ENV_VAR, str(stricter))
    monkeypatch.setattr(transition, "today_utc",
                        lambda: date.fromisoformat(UNTIL))
    capsys.readouterr()

    code = main(["check", str(root / CERT)])

    assert code == 1
    assert ("GRACE_EXPIRED a.py:add (T-002, grace period ended on "
            f"{UNTIL})") in capsys.readouterr().out


def test_certify_applies_the_rule_once_the_period_is_over(
        project, stricter, monkeypatch):
    root = project({"a.py": TWO})
    _certify(root, RULES)
    monkeypatch.setattr(transition, "today_utc",
                        lambda: date.fromisoformat(UNTIL))

    code, data = _certify(root, stricter)

    assert code == 1 and "deprecated" not in data


def _grace_for(level, value, previous_threshold):
    """Deadline Grace gives an element with the measured value."""
    entity = Entity(kind="function", name="f", qualname="f",
                    language="python", path="a.py", first_line=1,
                    start_line=1, end_line=2, source_hash="h",
                    metrics={"parameter_count": value})
    item = {"kind": "function", "name": "f", "path": "a.py",
            "sha256": "h", "level": level, "children": []}
    previous = {"levels": ["gold", "silver"], "files": [item]}
    rule = Rule(id="T-002", name="p", title="P", scope="function",
                metric="parameter_count", operator="<=", threshold=1,
                severity="warning", transition=transition.Transition(
                    date(2999, 1, 1), previous_threshold))
    return transition.Grace(previous, date(2026, 12, 24)).deadline(
        rule, entity)


@pytest.mark.parametrize("level, value, previous, expected", [
    ("gold", 2, 2, date(2999, 1, 1)),
    ("gold", 3, 2, None),
    ("silver", 2, 2, None),
    ("gold", 9, None, date(2999, 1, 1)),
])
def test_grace_deadline(level, value, previous, expected):
    assert _grace_for(level, value, previous) == expected


@pytest.mark.parametrize("raw", [{}, {"until": "soon"}, "2027-03-01"])
def test_malformed_transition_is_rejected(raw):
    with pytest.raises(transition.TransitionError):
        transition.Transition.parse(raw, "T-002")


def test_transition_takes_part_in_the_rules_digest(rulebook, stricter):
    other = rules.load(stricter, ProjectConfig())

    assert other.digest != rulebook.digest
    assert other.rules[1].transition.until == date(2999, 1, 1)


def test_ruleset_with_a_bad_transition_names_the_file(tmp_path_factory):
    root = _rules_folder(tmp_path_factory, "threshold: 2,",
                         "threshold: 1, transition: {until: never},")

    with pytest.raises(rules.RulesError, match="sample.yaml"):
        rules.load(root, ProjectConfig())
