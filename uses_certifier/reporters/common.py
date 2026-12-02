# uses-cert: stamp-file GOLD F19F-756A-D50E-790E
"""Helpers shared by the output formats."""
from ..constants import BADGE_WIDTH

KIND_LABELS = {"module": "source files", "class": "classes",
               "function": "methods and functions"}


# uses-cert: stamp GOLD D97F-A954-FF3A-661A
def badge(level):
    """Short text badge of the level."""
    return f"[{level.upper()}]".ljust(BADGE_WIDTH)


# uses-cert: stamp GOLD 5171-20C6-F1AA-C09A
def describe(violation):
    """One-line description of a violation."""
    text = (f"{violation.rule_id} {violation.title} "
            f"(measured {violation.value}, threshold {violation.operator} "
            f"{violation.threshold})")
    return text + (" [suppressed]" if violation.suppressed else "")


# uses-cert: stamp GOLD 52E5-32B7-4353-6CC8
def with_violations(entity):
    """Default filter: only elements with violations."""
    return bool(entity.violations)


# uses-cert: stamp GOLD E46E-70C4-275F-32C6
def everything(entity):
    """Full filter: every element."""
    return entity is not None


# uses-cert: stamp GOLD B47A-8744-A58D-730E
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
