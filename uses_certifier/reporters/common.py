# uses-cert: stamp-file GOLD 2B24-BC50-DCA4-D9CD
"""Helpers shared by the output formats."""
from ..constants import BADGE_WIDTH

KIND_LABELS = {"module": "source files", "class": "classes",
               "function": "methods and functions"}


# uses-cert: stamp GOLD 5ED4-C7C5-6F1C-07E1
def badge(level):
    """Short text badge of the level."""
    return f"[{level.upper()}]".ljust(BADGE_WIDTH)


# uses-cert: stamp GOLD FA62-23A3-8E23-E9C9
def describe(violation):
    """One-line description of a violation."""
    text = (f"{violation.rule_id} {violation.title} "
            f"(measured {violation.value}, threshold {violation.operator} "
            f"{violation.threshold})")
    if violation.deprecated_until:
        return text + f" [DEPRECATED, fix by {violation.deprecated_until}]"
    return text + (" [suppressed]" if violation.suppressed else "")


# uses-cert: stamp GOLD 506E-233D-FB8A-AF38
def with_violations(entity):
    """Default filter: only elements with violations."""
    return bool(entity.violations)


# uses-cert: stamp GOLD D8DE-B7EF-35B9-4ADF
def everything(entity):
    """Full filter: every element."""
    return entity is not None


# uses-cert: stamp GOLD 57D7-4CBB-E2EF-CEDA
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
