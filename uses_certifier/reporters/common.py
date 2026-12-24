# uses-cert: stamp-file GOLD F8BD-5EB7-58B3-8A81
"""Helpers shared by the output formats."""
from ..constants import BADGE_WIDTH

KIND_LABELS = {"module": "source files", "class": "classes",
               "function": "methods and functions"}


# uses-cert: stamp GOLD 7D91-7D88-0196-3FF2
def badge(level):
    """Short text badge of the level."""
    return f"[{level.upper()}]".ljust(BADGE_WIDTH)


# uses-cert: stamp GOLD E6D1-CD8C-0388-5879
def describe(violation):
    """One-line description of a violation."""
    text = (f"{violation.rule_id} {violation.title} "
            f"(measured {violation.value}, threshold {violation.operator} "
            f"{violation.threshold})")
    if violation.deprecated_until:
        return text + f" [DEPRECATED, fix by {violation.deprecated_until}]"
    return text + (" [suppressed]" if violation.suppressed else "")


# uses-cert: stamp GOLD 3FA5-E30E-76CF-A810
def with_violations(entity):
    """Default filter: only elements with violations."""
    return bool(entity.violations)


# uses-cert: stamp GOLD 0202-0F5A-090F-56C7
def everything(entity):
    """Full filter: every element."""
    return entity is not None


# uses-cert: stamp GOLD F4EC-0D6D-0C07-3262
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
