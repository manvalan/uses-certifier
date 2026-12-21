"""The build check fails when the rules changed since the certification,
and when no rules can be found."""
import shutil
from unittest.mock import patch

import pytest

from uses_certifier import certificate, config, rules, versions
from uses_certifier.cli import main
from uses_certifier.constants import EXIT_FAILED, EXIT_OK
from uses_certifier.constants import EXIT_RULES_CHANGED

from conftest import RULES

CODE = 'def add(a, b):\n    """Sum."""\n    return a + b\n'
TRIGGER = "threshold: 3,"


def certify(root, rules_folder=RULES, extra=()):
    """Certify root with the given rules; return the certificate path."""
    path = root / config.CERTIFICATE
    code = main(["certify", str(root), "--rules", str(rules_folder),
                 "--certificate", str(path), *extra])
    assert code == EXIT_OK
    return path


def changed_rules(folder):
    """A copy of the test rules with one threshold changed."""
    copy = folder / "changed-rules"
    shutil.copytree(RULES, copy)
    sample = copy / "rules" / "sample.yaml"
    sample.write_text(sample.read_text().replace(TRIGGER, "threshold: 4,",
                                                 1))
    return copy


@pytest.fixture
def certified(project):
    """A project certified with the test rules: its certificate path."""
    return certify(project({"a.py": CODE}))


def legacy_certificate(root, version):
    """Certify root as uses-certifier `version` did: no rules digest."""
    empty = patch.object(rules.RuleBook, "digest", property(lambda _: ""))
    old = patch.object(certificate, "__version__", version)
    with empty, old:
        return certify(root)


def test_same_rules_pass(certified, capsys):
    assert main(["check", str(certified), "--rules", str(RULES)]) == EXIT_OK
    assert "Certification check OK" in capsys.readouterr().out


def test_changed_rules_fail_with_their_own_exit_code(
        certified, tmp_path_factory, capsys):
    copy = changed_rules(tmp_path_factory.mktemp("copy"))
    code = main(["check", str(certified), "--rules", str(copy)])
    out = capsys.readouterr().out
    recorded = certificate.read(certified)["rules"]["digest"]
    current = rules.load(copy, config.ProjectConfig()).digest
    assert code == EXIT_RULES_CHANGED
    assert "rules changed since certification" in out
    assert "certify . --certificate" in out
    assert recorded[:12] in out and current[:12] in out
    assert str(copy) in out


def test_missing_rules_fail(certified, monkeypatch, tmp_path_factory, capsys):
    monkeypatch.delenv(rules.ENV_VAR, raising=False)
    monkeypatch.setenv("USES_RULES_CACHE", str(tmp_path_factory.mktemp("c")))
    assert main(["check", str(certified)]) == EXIT_FAILED
    err = capsys.readouterr().err
    assert "Rules not found" in err and rules.ENV_VAR in err


def test_rules_changed_in_migration_mode(project, tmp_path_factory, capsys):
    root = project({"a.py": CODE, ".uses-certifier.yaml": "mode: migration\n"})
    path = certify(root)
    copy = changed_rules(tmp_path_factory.mktemp("copy"))
    assert main(["check", str(path), "--rules", str(copy)]) == (
        EXIT_RULES_CHANGED)
    assert "rules changed since certification" in capsys.readouterr().out


def test_legacy_certificate_without_digest_passes(project, capsys):
    path = legacy_certificate(project({"a.py": CODE}), "0.6.0")
    assert main(["check", str(path), "--rules", str(RULES)]) == EXIT_OK
    assert "without a rules digest" in capsys.readouterr().out


def test_certificate_without_digest_from_0_7_fails(project, capsys):
    path = legacy_certificate(project({"a.py": CODE}), "0.7.0")
    assert main(["check", str(path), "--rules", str(RULES)]) == (
        EXIT_RULES_CHANGED)
    assert "rules changed since certification" in capsys.readouterr().out


def test_version_comparison_is_numeric():
    assert versions.is_before("0.6.0", "0.7.0")
    assert not versions.is_before("0.7.0", "0.7.0")
    assert not versions.is_before("0.10.0", "0.7.0")


@pytest.mark.parametrize("text", ["", "dev", "0.x.1"])
def test_unknown_version_is_not_before(text):
    assert not versions.is_before(text, "0.7.0")
