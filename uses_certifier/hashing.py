# uses-cert: stamp-file GOLD 9378-8E54-E75B-4DC3
"""Fingerprints of code and rules."""
import hashlib
import json


# uses-cert: stamp GOLD 0D4A-12D5-1E5B-7CFD
def digest(text):
    """Hex SHA-256 of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# uses-cert: stamp GOLD F06F-5AE5-262D-0A11
def lines_digest(lines):
    """Fingerprint of a block of lines, ignoring trailing whitespace."""
    return digest("\n".join(line.rstrip() for line in lines))


# uses-cert: stamp GOLD CF7F-4E8B-F08F-CF99
def json_digest(data):
    """Stable fingerprint of a JSON-serialisable structure."""
    return digest(json.dumps(data, sort_keys=True, default=str))
