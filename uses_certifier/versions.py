# uses-cert: stamp-file GOLD 0BC6-F50C-E226-E92A
"""Comparison of certifier versions written as major.minor.patch."""


# uses-cert: stamp GOLD FF64-84FE-1C29-5FE5
def parse(text):
    """Numbers of a version text, as a tuple; () when it is not numeric."""
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError:
        return ()


# uses-cert: stamp GOLD 27FD-AB46-DB0F-1F5C
def is_before(version, limit):
    """True when version is numeric and lower than limit."""
    parsed = parse(version)
    return bool(parsed) and parsed < parse(limit)
