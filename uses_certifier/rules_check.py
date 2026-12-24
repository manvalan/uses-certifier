# uses-cert: stamp-file GOLD 987A-8DCE-31EA-ED6B
"""Do the current rules match the rules that issued the certificate?

The certificate records the digest of the rules it was issued with. The
build check compares it with the digest of the rules it finds now. A
certificate without a digest is accepted only when it is unsigned and was
issued before the digest existed (see LEGACY_DIGEST_BEFORE).
"""
from .constants import DIGEST_PREFIX, LEGACY_DIGEST_BEFORE
from .versions import is_before

NO_DIGEST = "none"


# uses-cert: stamp GOLD 6798-4BB9-EDE5-3016
def matches(data, current):
    """True when the certificate was issued with the current rules, or
    when it predates the rules digest."""
    recorded = data["rules"]["digest"]
    if recorded:
        return recorded == current
    return is_legacy(data)


# uses-cert: stamp GOLD 83EE-2E4D-085A-1C4C
def is_legacy(data):
    """True for an unsigned certificate issued before the rules digest."""
    version = certifier_version(data)
    return not data["signed"] and is_before(version, LEGACY_DIGEST_BEFORE)


# uses-cert: stamp GOLD 851A-FD32-CC48-12AF
def certifier_version(data):
    """Version of uses-certifier that issued the certificate."""
    return data.get("certifier", {}).get("version", "")


# uses-cert: stamp GOLD F863-5EF8-2E22-CA26
def legacy_note(data):
    """Note for a legacy certificate, whose rules are not compared."""
    return (f"certificate issued by uses-certifier "
            f"{certifier_version(data)} without a rules digest: "
            "rules not compared")


# uses-cert: stamp GOLD C6F1-3FA2-32D9-2A11
def changed_message(data, current, location):
    """Explanation of a failed rules comparison."""
    recorded = _short(data["rules"]["digest"])
    return ("rules changed since certification: run `uses-certifier "
            "certify . --certificate`\n"
            f"  certified with rules {recorded}, current rules "
            f"{_short(current)} from {location}")


# uses-cert: stamp GOLD 6920-808B-E4E2-1AD0
def _short(digest):
    """The first characters of a digest, for people to compare."""
    return digest[:DIGEST_PREFIX] or NO_DIGEST
