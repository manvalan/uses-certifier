# uses-cert: stamp-file GOLD 3B7A-4553-8A38-2E02
"""Fingerprints of code and rules."""
import hashlib
import json


# uses-cert: stamp GOLD B09A-47E9-3788-66B3
def digest(text):
    """Hex SHA-256 of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# uses-cert: stamp GOLD C5B2-8CC3-3599-7149
def lines_digest(lines):
    """Fingerprint of a block of lines, ignoring trailing whitespace."""
    return digest("\n".join(line.rstrip() for line in lines))


# uses-cert: stamp GOLD 2FFF-BFEC-BD3B-2AFF
def json_digest(data):
    """Stable fingerprint of a JSON-serialisable structure."""
    return digest(json.dumps(data, sort_keys=True, default=str))
