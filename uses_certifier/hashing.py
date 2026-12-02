# uses-cert: stamp-file GOLD 37C6-A837-7BE2-5CB6
"""Fingerprints of code and rules."""
import hashlib
import json


# uses-cert: stamp GOLD C6B5-1356-2FF6-1E62
def digest(text):
    """Hex SHA-256 of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# uses-cert: stamp GOLD 8199-23BE-C30B-10CF
def lines_digest(lines):
    """Fingerprint of a block of lines, ignoring trailing whitespace."""
    return digest("\n".join(line.rstrip() for line in lines))


# uses-cert: stamp GOLD 1E96-092A-8B77-C7AF
def json_digest(data):
    """Stable fingerprint of a JSON-serialisable structure."""
    return digest(json.dumps(data, sort_keys=True, default=str))
