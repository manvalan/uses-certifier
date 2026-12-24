# uses-cert: stamp-file GOLD 4745-58EC-789E-1736
"""Do the current rules match the rules that issued the certificate?

The certificate records the digest of the rules it was issued with. The
build check compares it with the digest of the rules it finds now. A
certificate without a digest is accepted only when it is unsigned and was
issued before the digest existed (see LEGACY_DIGEST_BEFORE).
"""
from .constants import DIGEST_PREFIX, LEGACY_DIGEST_BEFORE
from .versions import is_before

NO_DIGEST = "none"


# uses-cert: stamp GOLD 1AA3-19CE-B001-3190
def matches(data, current):
    """True when the certificate was issued with the current rules, or
    when it predates the rules digest."""
    recorded = data["rules"]["digest"]
    if recorded:
        return recorded == current
    return is_legacy(data)


# uses-cert: stamp GOLD D0A7-4A38-E959-A97B
def is_legacy(data):
    """True for an unsigned certificate issued before the rules digest."""
    version = certifier_version(data)
    return not data["signed"] and is_before(version, LEGACY_DIGEST_BEFORE)


# uses-cert: stamp GOLD 8D6A-4534-854D-DAC7
def certifier_version(data):
    """Version of uses-certifier that issued the certificate."""
    return data.get("certifier", {}).get("version", "")


# uses-cert: stamp GOLD 5E0D-7310-FF5A-BE7B
def legacy_note(data):
    """Note for a legacy certificate, whose rules are not compared."""
    return (f"certificate issued by uses-certifier "
            f"{certifier_version(data)} without a rules digest: "
            "rules not compared")


# uses-cert: stamp GOLD 911B-B478-469C-C4A4
def changed_message(data, current, location):
    """Explanation of a failed rules comparison."""
    recorded = _short(data["rules"]["digest"])
    return ("rules changed since certification: run `uses-certifier "
            "certify . --certificate`\n"
            f"  certified with rules {recorded}, current rules "
            f"{_short(current)} from {location}")


# uses-cert: stamp GOLD DAA3-1D8A-3F25-0E28
def _short(digest):
    """The first characters of a digest, for people to compare."""
    return digest[:DIGEST_PREFIX] or NO_DIGEST
