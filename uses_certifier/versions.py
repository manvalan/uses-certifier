# uses-cert: stamp-file GOLD E05A-68BE-B9CE-0844
"""Comparison of certifier versions written as major.minor.patch."""


# uses-cert: stamp GOLD C895-D5F7-867E-3D54
def parse(text):
    """Numbers of a version text, as a tuple; () when it is not numeric."""
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError:
        return ()


# uses-cert: stamp GOLD 0958-51A0-D9FD-2664
def is_before(version, limit):
    """True when version is numeric and lower than limit."""
    parsed = parse(version)
    return bool(parsed) and parsed < parse(limit)
