# uses-cert: stamp-file GOLD 631F-AC72-109B-1204
"""Fingerprints of code and rules."""
import hashlib
import json


# uses-cert: stamp GOLD D380-8F43-C33B-3D4B
def digest(text):
    """Hex SHA-256 of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# uses-cert: stamp GOLD 919B-33FC-8029-0DDB
def lines_digest(lines):
    """Fingerprint of a block of lines, ignoring trailing whitespace."""
    return digest("\n".join(line.rstrip() for line in lines))


# uses-cert: stamp GOLD 1A80-E14C-1519-5432
def json_digest(data):
    """Stable fingerprint of a JSON-serialisable structure."""
    return digest(json.dumps(data, sort_keys=True, default=str))
