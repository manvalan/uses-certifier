# uses-cert: stamp-file GOLD F9BC-D6A8-CA9D-639B
"""Do the current rules match the rules that issued the certificate?

The certificate records the digest of the rules it was issued with. The
build check compares it with the digest of the rules it finds now. A
certificate without a digest is accepted only when it is unsigned and was
issued before the digest existed (see LEGACY_DIGEST_BEFORE).
"""
from .constants import DIGEST_PREFIX, LEGACY_DIGEST_BEFORE
from .versions import is_before

NO_DIGEST = "none"


# uses-cert: stamp GOLD B799-009C-B8BE-5D6F
def matches(data, current):
    """True when the certificate was issued with the current rules, or
    when it predates the rules digest."""
    recorded = data["rules"]["digest"]
    if recorded:
        return recorded == current
    return is_legacy(data)


# uses-cert: stamp GOLD 37A2-B347-8B3F-B9AE
def is_legacy(data):
    """True for an unsigned certificate issued before the rules digest."""
    version = certifier_version(data)
    return not data["signed"] and is_before(version, LEGACY_DIGEST_BEFORE)


# uses-cert: stamp GOLD CF78-096A-E017-8858
def certifier_version(data):
    """Version of uses-certifier that issued the certificate."""
    return data.get("certifier", {}).get("version", "")


# uses-cert: stamp GOLD 07AF-8932-424F-CB1F
def legacy_note(data):
    """Note for a legacy certificate, whose rules are not compared."""
    return (f"certificate issued by uses-certifier "
            f"{certifier_version(data)} without a rules digest: "
            "rules not compared")


# uses-cert: stamp GOLD CE14-83BB-F830-AB89
def changed_message(data, current, location):
    """Explanation of a failed rules comparison."""
    recorded = _short(data["rules"]["digest"])
    return ("rules changed since certification: run `uses-certifier "
            "certify . --certificate`\n"
            f"  certified with rules {recorded}, current rules "
            f"{_short(current)} from {location}")


# uses-cert: stamp GOLD F42C-F242-C17A-1D12
def _short(digest):
    """The first characters of a digest, for people to compare."""
    return digest[:DIGEST_PREFIX] or NO_DIGEST
