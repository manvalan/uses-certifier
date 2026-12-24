# uses-cert: stamp-file GOLD BB17-1488-B8CF-D0DB
"""Comparison of certifier versions written as major.minor.patch."""


# uses-cert: stamp GOLD 167D-F34D-FDAA-C5D8
def parse(text):
    """Numbers of a version text, as a tuple; () when it is not numeric."""
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError:
        return ()


# uses-cert: stamp GOLD 34B6-8DD4-44DC-51B2
def is_before(version, limit):
    """True when version is numeric and lower than limit."""
    parsed = parse(version)
    return bool(parsed) and parsed < parse(limit)
