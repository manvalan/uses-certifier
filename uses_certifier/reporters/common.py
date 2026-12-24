# uses-cert: stamp-file GOLD A921-5347-F432-855A
"""Helpers shared by the output formats."""
from ..constants import BADGE_WIDTH

KIND_LABELS = {"module": "source files", "class": "classes",
               "function": "methods and functions"}


# uses-cert: stamp GOLD 3BEE-0052-2659-07C4
def badge(level):
    """Short text badge of the level."""
    return f"[{level.upper()}]".ljust(BADGE_WIDTH)


# uses-cert: stamp GOLD CD42-D069-71BA-A32C
def describe(violation):
    """One-line description of a violation."""
    text = (f"{violation.rule_id} {violation.title} "
            f"(measured {violation.value}, threshold {violation.operator} "
            f"{violation.threshold})")
    if violation.deprecated_until:
        return text + f" [DEPRECATED, fix by {violation.deprecated_until}]"
    return text + (" [suppressed]" if violation.suppressed else "")


# uses-cert: stamp GOLD D8DD-14A7-5F1A-8173
def with_violations(entity):
    """Default filter: only elements with violations."""
    return bool(entity.violations)


# uses-cert: stamp GOLD D320-5B7B-25D3-0C27
def everything(entity):
    """Full filter: every element."""
    return entity is not None


# uses-cert: stamp GOLD 7A65-087F-0D12-2607
def summary_rows(cert):
    """(kind, level, count) rows sorted by kind and level."""
    counts = {}
    for entity in cert.entities():
        key = (entity.kind, entity.level)
        counts[key] = counts.get(key, 0) + 1
    order = list(KIND_LABELS)
    return sorted(((k, lvl, n) for (k, lvl), n in counts.items()),
                  key=lambda row: (order.index(row[0]),
                                   cert.ladder.order(row[1])))
