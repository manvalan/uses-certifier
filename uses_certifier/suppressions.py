# uses-cert: stamp-file GOLD 50F0-C731-82A4-02FD
"""Reading of uses-cert: ignore[...] directives in comments."""
import re

from . import markers

IDS = re.compile(r"uses-cert:\s*(ignore-file|ignore)(?:\[([^\]]*)\])?")
ALL = "*"


# uses-cert: stamp GOLD 651B-553A-09D6-0448
def parse_directive(line):
    """Return (kind, set of ids) or None when the line has no directive."""
    if markers.kind(line) not in ("ignore", "ignore-file"):
        return None
    match = IDS.search(line)
    kind, ids = match.group(1), match.group(2)
    if not ids:
        return kind, {ALL}
    return kind, {item.strip() for item in ids.split(",") if item.strip()}


# uses-cert: stamp GOLD 1261-59A1-D1C1-B0F5
def for_definition(lines, first_line, def_line):
    """Ids suppressed for a definition: the marker block above it and
    the lines from its decorators to its definition line (1-based)."""
    start = markers.block_above(lines, first_line)
    return _collect(lines[start:def_line], "ignore")


# uses-cert: stamp GOLD 3A50-5663-5766-9A19
def file_ids(lines):
    """Ids suppressed for the whole source by ignore-file directives."""
    return _collect(lines, "ignore-file")


# uses-cert: stamp GOLD 446C-8A1F-4D41-F57B
def _collect(lines, wanted):
    """Union of the ids of every directive of the wanted kind."""
    found = set()
    for line in lines:
        parsed = parse_directive(line)
        if parsed and parsed[0] == wanted:
            found |= parsed[1]
    return found


# uses-cert: stamp GOLD 4FA5-00C7-883B-0D90
def is_suppressed(rule_id, suppressed):
    """True when the rule is among the suppressed ones."""
    return ALL in suppressed or rule_id in suppressed
