# uses-cert: stamp-file GOLD ED7D-AD4F-19C1-BD42
"""Comparison of certifier versions written as major.minor.patch."""


# uses-cert: stamp GOLD 3275-A760-59FB-2A6F
def parse(text):
    """Numbers of a version text, as a tuple; () when it is not numeric."""
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError:
        return ()


# uses-cert: stamp GOLD 86D7-EBBA-CD53-F26E
def is_before(version, limit):
    """True when version is numeric and lower than limit."""
    parsed = parse(version)
    return bool(parsed) and parsed < parse(limit)
