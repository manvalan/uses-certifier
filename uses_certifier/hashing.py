# uses-cert: stamp-file GOLD A99F-B7AD-9CC6-8B20
"""Fingerprints of code and rules."""
import hashlib
import json


# uses-cert: stamp GOLD 20FC-4721-D58B-8495
def digest(text):
    """Hex SHA-256 of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# uses-cert: stamp GOLD 92AA-8DCC-9EC2-41DD
def lines_digest(lines):
    """Fingerprint of a block of lines, ignoring trailing whitespace."""
    return digest("\n".join(line.rstrip() for line in lines))


# uses-cert: stamp GOLD 3AD9-8A82-95B5-F783
def json_digest(data):
    """Stable fingerprint of a JSON-serialisable structure."""
    return digest(json.dumps(data, sort_keys=True, default=str))
