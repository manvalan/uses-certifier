# uses-cert: stamp-file GOLD 7290-76E0-49E9-5250
"""Comparison of certifier versions written as major.minor.patch."""


# uses-cert: stamp GOLD DBA2-6259-6139-9E13
def parse(text):
    """Numbers of a version text, as a tuple; () when it is not numeric."""
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError:
        return ()


# uses-cert: stamp GOLD BF45-0DBD-D049-F21F
def is_before(version, limit):
    """True when version is numeric and lower than limit."""
    parsed = parse(version)
    return bool(parsed) and parsed < parse(limit)
