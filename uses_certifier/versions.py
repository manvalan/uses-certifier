# uses-cert: stamp-file GOLD C4E8-3793-67C3-46F7
"""Comparison of certifier versions written as major.minor.patch."""


# uses-cert: stamp GOLD 0E3E-18A1-6E8B-0128
def parse(text):
    """Numbers of a version text, as a tuple; () when it is not numeric."""
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError:
        return ()


# uses-cert: stamp GOLD 51EB-0F19-F188-2A75
def is_before(version, limit):
    """True when version is numeric and lower than limit."""
    parsed = parse(version)
    return bool(parsed) and parsed < parse(limit)
