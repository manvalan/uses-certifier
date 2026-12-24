"""Functions whose signature an external framework imposes.

In the test rules T-002 (at most 2 parameters) is marked signature_rule
by the signature_rulebook fixture; T-001 (complexity) is not.
"""
import shutil
from dataclasses import asdict

import pytest

from uses_certifier import certificate, certifier, config, rules
from uses_certifier.check import check
from uses_certifier.hashing import json_digest
from uses_certifier.migration import Policy
from uses_certifier.reporters import console
from uses_certifier.signing import Signer

from conftest import RULES

MARKER = "uses-cert: external-signature[esp_blockdev_ops_t::read] ESP-IDF"

DECLARED = f'''
# {MARKER}
def read_op(dev, dst, size):
    """Imposed by the block device table."""
    return dev
'''

TRAILING = f'''
def read_op(dev, dst, size):  # {MARKER}
    """Imposed by the block device table."""
    return dev
'''

COMPLEX = f'''
# {MARKER}
def read_op(dev, dst, size):
    """Imposed, but too complex."""
    if dev:
        return 1
    if dst:
        return 2
    if size:
        return 3
    return 0
'''

CPP = f'''
// {MARKER}
static int readOp(int dev, char *dst, int size, long addr, int len)
{{
    return dev;
}}
'''

PLAIN = '''
def read_op(dev, dst, size):
    """Our own signature."""
    return dev
'''


@pytest.fixture
def signature_rulebook(tmp_path_factory):
    """Test rules with T-002 marked as a signature rule."""
    root = tmp_path_factory.mktemp("rules")
    shutil.copytree(RULES, root, dirs_exist_ok=True)
    sample = root / "rules" / "sample.yaml"
    text = sample.read_text().replace(
        "severity: warning}", "severity: warning, signature_rule: true}", 1)
    sample.write_text(text)
    return rules.load(root, config.ProjectConfig())


def certify(root, rulebook):
    return certifier.certify(root, rulebook, config.ProjectConfig(),
                             Signer())


def violations(cert):
    return [v.rule_id for e in cert.entities() for v in e.violations]


def issue(root, rulebook):
    path = root / config.CERTIFICATE
    path.parent.mkdir(exist_ok=True)
    return certificate.write(certify(root, rulebook), path), path


def run_check(path):
    data = certificate.read(path)
    root = certificate.sources_root(path, data)
    sources = certifier.discover(root, config.ProjectConfig())
    return check(data, sources, Signer(), Policy(""))


def test_signature_rule_is_read(signature_rulebook):
    marked = {r.id: r.signature_rule for r in signature_rulebook.rules}
    assert marked["T-002"] and not marked["T-001"]


@pytest.mark.parametrize("code", [DECLARED, TRAILING])
def test_declared_function_is_exempt_from_signature_rules(
        project, signature_rulebook, code):
    cert = certify(project({"a.py": code}), signature_rulebook)
    assert violations(cert) == []
    assert cert.level == "gold"


def test_without_marker_the_signature_rule_applies(project,
                                                    signature_rulebook):
    cert = certify(project({"a.py": PLAIN}), signature_rulebook)
    assert violations(cert) == ["T-002"]


def test_marker_does_not_exempt_other_rules(project, signature_rulebook):
    cert = certify(project({"a.py": COMPLEX}), signature_rulebook)
    assert violations(cert) == ["T-001"]


def test_marker_does_not_exempt_unmarked_rules(project, rulebook):
    cert = certify(project({"a.py": DECLARED}), rulebook)
    assert violations(cert) == ["T-002"]


def test_cpp_function_is_exempt(project, signature_rulebook):
    cert = certify(project({"block.cpp": CPP}), signature_rulebook)
    function = cert.modules[0].children[0]
    assert function.external_signature.imposed_by == \
        "esp_blockdev_ops_t::read"
    assert "T-002" not in violations(cert)


@pytest.mark.parametrize("marker", [
    "uses-cert: external-signature ESP-IDF",
    "uses-cert: external-signature[] ESP-IDF",
    "uses-cert: external-signature[esp_blockdev_ops_t::read]",
])
def test_incomplete_marker_is_refused(project, signature_rulebook, marker):
    code = PLAIN.replace("def read_op", f"# {marker}\ndef read_op")
    cert = certify(project({"a.py": code}), signature_rulebook)
    assert "external-signature needs" in cert.failures["a.py"]
    assert cert.level == "none"


def test_marker_on_no_function_is_refused(project, signature_rulebook):
    code = PLAIN + f"\nVALUE = 0  # {MARKER}\n"
    cert = certify(project({"a.py": code}), signature_rulebook)
    assert "not on a function" in cert.failures["a.py"]


def test_two_markers_on_one_function_are_refused(project,
                                                 signature_rulebook):
    code = DECLARED.replace("def read_op", f"# {MARKER}\ndef read_op")
    cert = certify(project({"a.py": code}), signature_rulebook)
    assert "more than one" in cert.failures["a.py"]


def test_marker_in_a_body_is_refused(project, signature_rulebook):
    code = PLAIN.replace("    return dev", f"    # {MARKER}\n    return dev")
    cert = certify(project({"a.py": code}), signature_rulebook)
    assert "not on a function" in cert.failures["a.py"]


def test_certificate_lists_external_signatures(project, signature_rulebook):
    data, _ = issue(project({"a.py": DECLARED}), signature_rulebook)
    assert data["external_signatures"] == [{
        "path": "a.py", "function": "read_op", "line": 3,
        "imposed_by": "esp_blockdev_ops_t::read", "framework": "ESP-IDF"}]


def test_certificate_without_declarations_has_no_section(project,
                                                         signature_rulebook):
    data, _ = issue(project({"a.py": PLAIN}), signature_rulebook)
    assert "external_signatures" not in data


def test_check_passes_with_unchanged_declarations(project,
                                                  signature_rulebook):
    _, path = issue(project({"a.py": DECLARED}), signature_rulebook)
    assert run_check(path).ok


def test_check_fails_when_a_marker_is_removed(project, signature_rulebook):
    root = project({"a.py": DECLARED})
    _, path = issue(root, signature_rulebook)
    (root / "a.py").write_text(DECLARED.replace(f"# {MARKER}\n", ""))
    result = run_check(path)
    assert not result.ok
    assert any("external signatures changed" in item
               for item in result.invalid)


def test_check_fails_when_a_marker_is_added(project, signature_rulebook):
    root = project({"a.py": PLAIN})
    _, path = issue(root, signature_rulebook)
    (root / "a.py").write_text(PLAIN.replace(
        "def read_op", f"# {MARKER}\ndef read_op"))
    assert not run_check(path).ok


def test_console_report_lists_external_signatures(project,
                                                  signature_rulebook):
    cert = certify(project({"a.py": DECLARED}), signature_rulebook)
    text = console.render(cert)
    assert "External signatures (signature rules not applied):" in text
    assert "a.py:3 read_op - esp_blockdev_ops_t::read, ESP-IDF" in text


def test_rules_without_the_mark_keep_their_fingerprint(rulebook):
    before = json_digest({
        "rules": [{k: v for k, v in asdict(r).items()
                   if k not in ("signature_rule", "transition")}
                  for r in rulebook.rules],
        "cert": rulebook.certification})
    assert rulebook.digest == before


def test_marking_a_rule_changes_the_fingerprint(rulebook,
                                                signature_rulebook):
    assert rulebook.digest != signature_rulebook.digest
