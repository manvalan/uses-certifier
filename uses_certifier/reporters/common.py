# uses-cert: stamp-file GOLD 762D-6C19-C5A3-6E32
"""Helpers shared by the output formats."""

KIND_LABELS = {"module": "source files", "class": "classes",
               "function": "methods and functions"}


# uses-cert: stamp GOLD 2A47-F612-477B-53C4
def badge(level):
    """Short text badge of the level."""
    return f"[{level.upper()}]".ljust(8)


# uses-cert: stamp GOLD 0606-6182-2F10-2D23
def describe(violation):
    """One-line description of a violation."""
    text = (f"{violation.rule_id} {violation.title} "
            f"(measured {violation.value}, threshold {violation.operator} "
            f"{violation.threshold})")
    return text + (" [suppressed]" if violation.suppressed else "")


# uses-cert: stamp GOLD E495-CCA6-9969-4934
def with_violations(entity):
    """Default filter: only elements with violations."""
    return bool(entity.violations)


# uses-cert: stamp GOLD 27BA-824B-E9EE-F743
def everything(entity):
    """Full filter: every element."""
    return entity is not None


# uses-cert: stamp GOLD FB7D-BFF6-409D-B121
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
