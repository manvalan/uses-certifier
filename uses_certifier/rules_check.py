# uses-cert: stamp-file GOLD 8F5C-75E7-4449-3F87
"""Do the current rules match the rules that issued the certificate?

The certificate records the digest of the rules it was issued with. The
build check compares it with the digest of the rules it finds now. A
certificate without a digest is accepted only when it is unsigned and was
issued before the digest existed (see LEGACY_DIGEST_BEFORE).
"""
from .constants import DIGEST_PREFIX, LEGACY_DIGEST_BEFORE
from .versions import is_before

NO_DIGEST = "none"


# uses-cert: stamp GOLD 07E7-982F-C1F2-BA0A
def matches(data, current):
    """True when the certificate was issued with the current rules, or
    when it predates the rules digest."""
    recorded = data["rules"]["digest"]
    if recorded:
        return recorded == current
    return is_legacy(data)


# uses-cert: stamp GOLD AAEF-94F6-E4C5-6CF8
def is_legacy(data):
    """True for an unsigned certificate issued before the rules digest."""
    version = certifier_version(data)
    return not data["signed"] and is_before(version, LEGACY_DIGEST_BEFORE)


# uses-cert: stamp GOLD 618D-E8AF-781F-53F2
def certifier_version(data):
    """Version of uses-certifier that issued the certificate."""
    return data.get("certifier", {}).get("version", "")


# uses-cert: stamp GOLD 11DC-1D90-3774-72F5
def legacy_note(data):
    """Note for a legacy certificate, whose rules are not compared."""
    return (f"certificate issued by uses-certifier "
            f"{certifier_version(data)} without a rules digest: "
            "rules not compared")


# uses-cert: stamp GOLD 2CB6-D8B6-0293-BA7B
def changed_message(data, current, location):
    """Explanation of a failed rules comparison."""
    recorded = _short(data["rules"]["digest"])
    return ("rules changed since certification: run `uses-certifier "
            "certify . --certificate`\n"
            f"  certified with rules {recorded}, current rules "
            f"{_short(current)} from {location}")


# uses-cert: stamp GOLD 357C-8308-495C-BB0D
def _short(digest):
    """The first characters of a digest, for people to compare."""
    return digest[:DIGEST_PREFIX] or NO_DIGEST
