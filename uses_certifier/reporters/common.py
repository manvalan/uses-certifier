# uses-cert: stamp-file GOLD 6D76-9285-F42E-9A7C
"""Helpers shared by the output formats."""
from ..constants import BADGE_WIDTH

KIND_LABELS = {"module": "source files", "class": "classes",
               "function": "methods and functions"}


# uses-cert: stamp GOLD 1EA8-4D6C-528F-181F
def badge(level):
    """Short text badge of the level."""
    return f"[{level.upper()}]".ljust(BADGE_WIDTH)


# uses-cert: stamp GOLD A667-537E-92C2-6CEB
def describe(violation):
    """One-line description of a violation."""
    text = (f"{violation.rule_id} {violation.title} "
            f"(measured {violation.value}, threshold {violation.operator} "
            f"{violation.threshold})")
    return text + (" [suppressed]" if violation.suppressed else "")


# uses-cert: stamp GOLD 0AA6-01ED-688F-5ACD
def with_violations(entity):
    """Default filter: only elements with violations."""
    return bool(entity.violations)


# uses-cert: stamp GOLD 4B48-B3F3-4583-B002
def everything(entity):
    """Full filter: every element."""
    return entity is not None


# uses-cert: stamp GOLD B076-9FBA-B14A-153A
def summary_rows(cert):
    """(kind, level, count) rows sorted by kind and level."""
    counts = {}
    for entity in cert.entities():
        key = (entity.kind, entity.level)
        counts[key] = counts.get(key, 0) + 1
    order = list(KIND_LABELS)
    return sorted(((k, lvl, n) for (k, lvl), n in counts.items()),
                  key=lambda row: (order.index(row[0]),
                                   cert.scorer.order(row[1])))
