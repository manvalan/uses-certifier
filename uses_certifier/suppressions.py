# uses-cert: stamp-file GOLD 81E3-44FC-0750-9DA4
"""Reading of uses-cert: ignore[...] directives in comments."""
import re

from . import markers

IDS = re.compile(r"uses-cert:\s*(ignore-file|ignore)(?:\[([^\]]*)\])?")
ALL = "*"


# uses-cert: stamp GOLD 1B83-0D51-34E8-7408
def parse_directive(line):
    """Return (kind, set of ids) or None when the line has no directive."""
    if markers.kind(line) not in ("ignore", "ignore-file"):
        return None
    match = IDS.search(line)
    kind, ids = match.group(1), match.group(2)
    if not ids:
        return kind, {ALL}
    return kind, {item.strip() for item in ids.split(",") if item.strip()}


# uses-cert: stamp GOLD BF33-8711-0ED6-F09A
def for_definition(lines, first_line, def_line):
    """Ids suppressed for a definition: the marker block above it and
    the lines from its decorators to its definition line (1-based)."""
    start = markers.block_above(lines, first_line)
    return _collect(lines[start:def_line], "ignore")


# uses-cert: stamp GOLD BF7D-B0D6-28F2-7B9D
def file_ids(lines):
    """Ids suppressed for the whole source by ignore-file directives."""
    return _collect(lines, "ignore-file")


# uses-cert: stamp GOLD 28A8-8011-CC1C-A6C8
def _collect(lines, wanted):
    """Union of the ids of every directive of the wanted kind."""
    found = set()
    for line in lines:
        parsed = parse_directive(line)
        if parsed and parsed[0] == wanted:
            found |= parsed[1]
    return found


# uses-cert: stamp GOLD 00A3-4372-30AD-0A80
def is_suppressed(rule_id, suppressed):
    """True when the rule is among the suppressed ones."""
    return ALL in suppressed or rule_id in suppressed
