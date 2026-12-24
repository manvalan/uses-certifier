# uses-cert: stamp-file GOLD 3B6A-A608-4C4D-D05B
"""Fingerprints of code and rules."""
import hashlib
import json


# uses-cert: stamp GOLD DCCE-8DD3-ACE1-685C
def digest(text):
    """Hex SHA-256 of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# uses-cert: stamp GOLD B94A-08CF-D5FA-B2DB
def lines_digest(lines):
    """Fingerprint of a block of lines, ignoring trailing whitespace."""
    return digest("\n".join(line.rstrip() for line in lines))


# uses-cert: stamp GOLD 2DAC-E719-81D4-B151
def json_digest(data):
    """Stable fingerprint of a JSON-serialisable structure."""
    return digest(json.dumps(data, sort_keys=True, default=str))
