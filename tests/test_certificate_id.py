"""The certificate code belongs to one certificate content only."""
import copy

import pytest

from uses_certifier import certificate, certifier, config
from uses_certifier.check import check
from uses_certifier.signing import Signer

CODE = '"""Module."""\n\n\ndef one():\n    """One."""\n    return 1\n'
STAMPS_ONLY_FORMAT = 3


@pytest.fixture
def issued(project, rulebook):
    """A valid certificate and the root of its sources."""
    root = project({"a.py": CODE})
    cert = certifier.certify(root, rulebook, config.ProjectConfig(),
                             Signer())
    return certificate.build(cert), root


def is_intact(data, root):
    """Does the certificate code match the certificate?"""
    sources = certifier.discover(root, config.ProjectConfig())
    return check(data, sources, Signer()).certificate_ok


def set_score(data):
    data["files"][0]["score"] = 1


def set_metric(data):
    data["files"][0]["children"][0]["metrics"]["length_lines"] = 1


def add_violation(data):
    data["files"][0]["children"][0]["violations"].append({"rule": "X"})


def set_summary(data):
    data["summary"] = {}


def set_version(data):
    data["certifier"]["version"] = "9.9.9"


def test_an_issued_certificate_is_intact(issued):
    assert is_intact(*issued)


@pytest.mark.parametrize("edit", [
    set_score, set_metric, add_violation, set_summary, set_version])
def test_any_edit_breaks_the_code(issued, edit):
    data, root = issued
    edited = copy.deepcopy(data)
    edit(edited)
    assert not is_intact(edited, root)


def test_older_certificates_keep_their_code(issued):
    data, root = issued
    stamps = [e["stamp"] for f in data["files"]
              for e in certificate.walk(f)]
    data["format"] = STAMPS_ONLY_FORMAT
    data["certificate_id"] = Signer().code(
        "certificate", data["rules"]["digest"], data["level"], *stamps)
    assert is_intact(data, root)


def test_a_signed_certificate_cannot_be_downgraded(project, rulebook):
    root = project({"a.py": CODE})
    signer = Signer(b"secret")
    cert = certifier.certify(root, rulebook, config.ProjectConfig(), signer)
    data = certificate.build(cert)
    data["format"] = STAMPS_ONLY_FORMAT
    sources = certifier.discover(root, config.ProjectConfig())
    assert not check(data, sources, signer).certificate_ok
