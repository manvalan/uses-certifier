# uses-cert: stamp-file GOLD 396F-BC00-7771-6F69
"""Stamp codes: unique to one element, one version of its code and one
version of the rules.

With a secret key (USES_CERT_KEY or --key-file) codes are HMAC-SHA256
signatures that cannot be forged without the key. Without a key they are
plain SHA-256 fingerprints: unique, but anyone can recompute them.
"""
import hashlib
import hmac
import os
from pathlib import Path

from .constants import CODE_GROUP_SIZE, CODE_GROUPS

KEY_ENV = "USES_CERT_KEY"


# uses-cert: stamp GOLD 603D-E014-5668-2BEF
class Signer:
    """Computes stamp and certificate codes."""

    # uses-cert: stamp GOLD 63E3-663F-9EB4-335B
    def __init__(self, key=b""):
        self.key = key

    # uses-cert: stamp GOLD 0408-30DB-94CC-C0C0
    @property
    def keyed(self):
        """True when codes are signed with a secret key."""
        return bool(self.key)

    # uses-cert: stamp GOLD 936D-CA26-8195-BC0F
    def code(self, *parts):
        """Code such as 7F3A-9C1E-2B4D-5A60 for the given parts."""
        message = "\x1f".join(str(part) for part in parts).encode("utf-8")
        if self.keyed:
            raw = hmac.new(self.key, message, hashlib.sha256).hexdigest()
        else:
            raw = hashlib.sha256(message).hexdigest()
        raw = raw.upper()
        return "-".join(raw[i * CODE_GROUP_SIZE:(i + 1) * CODE_GROUP_SIZE]
                        for i in range(CODE_GROUPS))

    # uses-cert: stamp GOLD E414-E054-7CDE-7333
    def stamp(self, entity, rules_digest, level):
        """Stamp code of one element at one level."""
        return self.code("stamp", entity.path, entity.kind, entity.qualname,
                         entity.source_hash, rules_digest, level)


# uses-cert: stamp GOLD 0C54-D749-8D7B-92E2
def load(key_file=None):
    """Signer from a key file, the environment variable, or unkeyed."""
    if key_file:
        return Signer(Path(key_file).read_bytes().strip())
    return Signer(os.environ.get(KEY_ENV, "").encode("utf-8"))
