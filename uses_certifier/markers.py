# uses-cert: stamp-file GOLD ABFA-CE9F-705F-E752
"""uses-cert comment markers: suppression directives, external
signatures and stamp lines."""
import re

MARKER = re.compile(
    r"uses-cert:\s*"
    r"(external-signature|ignore-file|ignore|stamp-file|stamp)\b")
OPENERS = ("#", "//", "--", "/*", "%", "!", ";")
STAMP = re.compile(
    r"uses-cert:\s*(?P<kind>stamp-file|stamp)\s+(?P<level>[A-Za-z]+)"
    r"\s+(?P<code>[0-9A-F-]+)")


# uses-cert: stamp GOLD E5A1-9213-68E9-0A46
def kind(line):
    """Marker kind on the line (ignore, stamp...) or None."""
    match = MARKER.search(line)
    return match.group(1) if match and _is_comment(line, match) else None


# uses-cert: stamp GOLD 135A-B8E6-CE60-E9CA
def _is_comment(line, match):
    """True when the marker sits in a comment.

    Stamps must be whole-line comments; ignore directives and external
    signatures may also trail code, as in:
    x = f()  # uses-cert: ignore[CC-001]
    """
    before = line[:match.start()].rstrip()
    if match.group(1).startswith("stamp"):
        return before.strip() in OPENERS
    return any(before.endswith(opener) for opener in OPENERS)


# uses-cert: stamp GOLD 09F3-F389-58CB-FF2F
def is_stamp(line):
    """True for a stamp line written by the certifier."""
    return kind(line) in ("stamp", "stamp-file")


# uses-cert: stamp GOLD 4674-5E1C-1CCF-DE20
def parse_stamp(line):
    """(kind, level, code) of a stamp line, or None."""
    match = STAMP.search(line)
    if not match or not is_stamp(line):
        return None
    return (match.group("kind"), match.group("level").lower(),
            match.group("code"))


# uses-cert: stamp GOLD 720E-3A4F-8877-609C
def strip_stamps(text):
    """The source without stamp lines: what the certifier analyses."""
    lines = text.splitlines(keepends=True)
    return "".join(line for line in lines if not is_stamp(line))


# uses-cert: stamp GOLD 005A-B8DE-BC66-2D61
def block_above(lines, first_line):
    """0-based index where the marker block right above a line begins."""
    index = first_line - 1
    while index > 0 and kind(lines[index - 1]):
        index -= 1
    return index


# uses-cert: stamp GOLD C9BF-D1A6-0432-B7C8
def line_map(text):
    """Original 1-based number of each line of the stamp-free source."""
    lines = text.splitlines()
    return [i + 1 for i, line in enumerate(lines) if not is_stamp(line)]
