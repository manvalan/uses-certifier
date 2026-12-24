"""Functions whose signature an external framework imposes."""
import dataclasses
import json
import shutil

import pytest

from uses_certifier import certificate, certifier, config, rules, signatures
from uses_certifier.cli import main
from uses_certifier.hashing import json_digest
from uses_certifier.reporters import FORMATS
from uses_certifier.signing import Signer

from conftest import RULES

MARKER = "# uses-cert: external-signature[ble_cmd_cb] ESP-IDF 6.1"

# T-002 (at most 2 parameters) is the signature rule of these tests.
CALLBACK = '''
def run(a, b, c):
    """Callback with three parameters."""
    return a + b + c
'''

COMPLEX_CALLBACK = '''
def pick(a, b, c):
    """Callback that is also too complex."""
    if a:
        return 1
    if b:
        return 2
    if c:
        return 3
    return 4
'''

CPP_CALLBACK = '''
// uses-cert: external-signature[esp_blockdev_ops_t::read] ESP-IDF 6.1
static int readOp(void *ctx, char *dst, int size) {
    return size;
}
'''


@pytest.fixture
def signature_rulebook(rulebook):
    """Test rules where T-002 measures only the signature."""
    rulebook.rules = [
        dataclasses.replace(rule, signature_rule=rule.id == "T-002")
        for rule in rulebook.rules]
    return rulebook


@pytest.fixture
def signature_rules(tmp_path):
    """A copy of the test rules folder where T-002 is a signature rule."""
    folder = tmp_path / "rules-copy"
    shutil.copytree(RULES, folder)
    sample = folder / "rules" / "sample.yaml"
    sample.write_text(sample.read_text().replace(
        "severity: warning}", "severity: warning, signature_rule: true}",
        1))
    return folder


def certify(root, rulebook):
    return certifier.certify(root, rulebook, config.ProjectConfig(),
                             Signer())


def function(cert, name):
    return next(e for e in cert.entities() if e.qualname == name)


def rule_ids(entity):
    return [v.rule_id for v in entity.violations]


def test_signature_rule_is_read_from_yaml(signature_rules):
    book = rules.load(signature_rules, config.ProjectConfig())
    marked = {r.id for r in book.rules if r.signature_rule}
    assert marked == {"T-002"}


def test_digest_unchanged_for_rules_without_signature_rule(rulebook):
    legacy = []
    for rule in rulebook.rules:
        data = dataclasses.asdict(rule)
        del data["signature_rule"]
        legacy.append(data)
    expected = json_digest({"rules": legacy,
                            "cert": rulebook.certification})
    assert rulebook.digest == expected


def test_digest_changes_when_a_rule_becomes_a_signature_rule(
        rulebook, signature_rulebook):
    plain = rules.load(RULES, config.ProjectConfig())
    assert signature_rulebook.digest != plain.digest


def test_without_marker_the_signature_rule_applies(
        project, signature_rulebook):
    cert = certify(project({"a.py": CALLBACK}), signature_rulebook)
    assert rule_ids(function(cert, "run")) == ["T-002"]


def test_marker_waives_only_signature_rules(project, signature_rulebook):
    cert = certify(project({"a.py": MARKER + CALLBACK}), signature_rulebook)
    entity = function(cert, "run")
    assert entity.violations == []
    assert entity.level == "gold"
    assert entity.external_signature == signatures.ExternalSignature(
        "ble_cmd_cb", "ESP-IDF 6.1")


def test_other_rules_still_apply(project, signature_rulebook):
    cert = certify(project({"a.py": MARKER + COMPLEX_CALLBACK}),
                   signature_rulebook)
    assert rule_ids(function(cert, "pick")) == ["T-001"]


def test_marker_on_the_definition_line(project, signature_rulebook):
    source = CALLBACK.replace("def run(a, b, c):",
                              "def run(a, b, c):  " + MARKER)
    cert = certify(project({"a.py": source}), signature_rulebook)
    assert function(cert, "run").violations == []


def test_marker_does_not_reach_the_next_function(
        project, signature_rulebook):
    cert = certify(project({"a.py": MARKER + CALLBACK + CALLBACK.replace(
        "run", "other")}), signature_rulebook)
    assert rule_ids(function(cert, "other")) == ["T-002"]


def test_marker_is_not_a_suppression_without_signature_rules(
        project, rulebook):
    cert = certify(project({"a.py": MARKER + CALLBACK}), rulebook)
    assert rule_ids(function(cert, "run")) == ["T-002"]


def test_cpp_function(project, signature_rulebook):
    cert = certify(project({"blockdev.cpp": CPP_CALLBACK}),
                   signature_rulebook)
    entity = function(cert, "readOp")
    assert "T-002" not in rule_ids(entity)
    assert entity.external_signature.external_type == (
        "esp_blockdev_ops_t::read")


@pytest.mark.parametrize("marker", [
    "# uses-cert: external-signature ESP-IDF 6.1",
    "# uses-cert: external-signature[] ESP-IDF 6.1",
    "# uses-cert: external-signature[ble_cmd_cb]",
    "# uses-cert: external-signature[ble_cmd_cb]   ",
])
def test_marker_without_type_or_framework_is_refused(
        project, signature_rulebook, marker):
    cert = certify(project({"a.py": marker + CALLBACK}), signature_rulebook)
    assert "MarkerError" in cert.failures["a.py"]
    assert "external type in brackets" in cert.failures["a.py"]
    assert cert.level == "none"


def test_cpp_marker_without_framework_is_refused(
        project, signature_rulebook):
    source = CPP_CALLBACK.replace(" ESP-IDF 6.1", "")
    cert = certify(project({"blockdev.cpp": source}), signature_rulebook)
    assert "MarkerError" in cert.failures["blockdev.cpp"]


def test_block_comment_closer_is_not_the_framework(
        project, signature_rulebook):
    source = CPP_CALLBACK.replace(
        "// uses-cert: external-signature[esp_blockdev_ops_t::read] "
        "ESP-IDF 6.1",
        "/* uses-cert: external-signature[esp_blockdev_ops_t::read] */")
    cert = certify(project({"blockdev.cpp": source}), signature_rulebook)
    assert "MarkerError" in cert.failures["blockdev.cpp"]


def test_two_markers_are_refused(project, signature_rulebook):
    source = MARKER + "\n" + MARKER + CALLBACK
    cert = certify(project({"a.py": source}), signature_rulebook)
    assert "more than one" in cert.failures["a.py"]


def test_marker_on_a_class_is_refused(project, signature_rulebook):
    source = MARKER + '\nclass Box:\n    """A box."""\n'
    cert = certify(project({"a.py": source}), signature_rulebook)
    assert "only to functions" in cert.failures["a.py"]


def test_marker_changes_the_fingerprint(project, signature_rulebook):
    plain = certify(project({"a.py": CALLBACK}), signature_rulebook)
    marked = certify(project({"a.py": MARKER + CALLBACK}),
                     signature_rulebook)
    assert (function(plain, "run").source_hash
            != function(marked, "run").source_hash)


def test_certificate_lists_external_signatures(project, signature_rulebook):
    cert = certify(project({"a.py": MARKER + CALLBACK}), signature_rulebook)
    data = certificate.build(cert)
    assert data["external_signatures"] == [{
        "path": "a.py", "name": "run", "line": 2,
        "external_type": "ble_cmd_cb", "framework": "ESP-IDF 6.1",
        "waived_rules": ["T-002"],
    }]


def test_certificate_without_markers_has_an_empty_list(project, rulebook):
    cert = certify(project({"a.py": CALLBACK}), rulebook)
    assert certificate.build(cert)["external_signatures"] == []


def test_reports_list_external_signatures(project, signature_rulebook):
    cert = certify(project({"a.py": MARKER + CALLBACK}), signature_rulebook)
    console = FORMATS["console"](cert)
    assert "External signatures (1):" in console
    assert "a.py:run l.2 ble_cmd_cb (ESP-IDF 6.1), waives T-002" in console
    assert "| `a.py:run` | `ble_cmd_cb` | ESP-IDF 6.1 | T-002 |" in (
        FORMATS["markdown"](cert))


def test_reports_without_markers_have_no_section(project, rulebook):
    cert = certify(project({"a.py": CALLBACK}), rulebook)
    assert "External signatures" not in FORMATS["console"](cert)
    assert "External signatures" not in FORMATS["markdown"](cert)


def test_cli_verbose_certificate_and_check(project, signature_rules,
                                           capsys):
    root = project({"a.py": MARKER + CALLBACK})
    out = root / "cert.json"
    assert main(["certify", str(root / "a.py"), "--rules",
                 str(signature_rules), "--verbose",
                 "--certificate", str(out)]) == 0
    assert "External signatures (1):" in capsys.readouterr().out
    data = json.loads(out.read_text())
    assert data["external_signatures"][0]["waived_rules"] == ["T-002"]
    assert main(["check", str(out), "--rules", str(signature_rules)]) == 0


def test_check_fails_when_the_marker_is_removed(project, signature_rules,
                                                capsys):
    root = project({"a.py": MARKER + CALLBACK})
    out = root / "cert.json"
    assert main(["certify", str(root / "a.py"), "--rules",
                 str(signature_rules), "--certificate", str(out)]) == 0
    (root / "a.py").write_text(CALLBACK)
    assert main(["check", str(out), "--rules", str(signature_rules)]) != 0
    capsys.readouterr()
