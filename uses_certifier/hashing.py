# uses-cert: stamp-file GOLD 7C38-8B44-D463-65B0
"""Fingerprints of code and rules."""
import hashlib
import json


# uses-cert: stamp GOLD E53B-E763-8774-2B88
def digest(text):
    """Hex SHA-256 of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# uses-cert: stamp GOLD BAE0-480E-0702-11C3
def lines_digest(lines):
    """Fingerprint of a block of lines, ignoring trailing whitespace."""
    return digest("\n".join(line.rstrip() for line in lines))


# uses-cert: stamp GOLD 342F-80BF-988E-1157
def json_digest(data):
    """Stable fingerprint of a JSON-serialisable structure."""
    return digest(json.dumps(data, sort_keys=True, default=str))
