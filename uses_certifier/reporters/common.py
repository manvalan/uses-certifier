# uses-cert: stamp-file GOLD 4208-F32B-D886-9F25
"""Helpers shared by the output formats."""
from ..constants import BADGE_WIDTH

KIND_LABELS = {"module": "source files", "class": "classes",
               "function": "methods and functions"}


# uses-cert: stamp GOLD F780-1752-9377-9753
def badge(level):
    """Short text badge of the level."""
    return f"[{level.upper()}]".ljust(BADGE_WIDTH)


# uses-cert: stamp GOLD 462B-FCAE-C942-683B
def describe(violation):
    """One-line description of a violation."""
    text = (f"{violation.rule_id} {violation.title} "
            f"(measured {violation.value}, threshold {violation.operator} "
            f"{violation.threshold})")
    return text + (" [suppressed]" if violation.suppressed else "")


# uses-cert: stamp GOLD 1486-22EC-BC88-5992
def with_violations(entity):
    """Default filter: only elements with violations."""
    return bool(entity.violations)


# uses-cert: stamp GOLD 3EFA-E40A-F375-4A33
def everything(entity):
    """Full filter: every element."""
    return entity is not None


# uses-cert: stamp GOLD CE59-39A7-B2D6-C5FB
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
