# uses-cert: stamp-file GOLD 41C4-0837-F2D4-83B3
"""Gradual migration of existing programs to certified code.

A source file that reaches the required level is *migrated*: from then
on the build checks it like in a strict project, and certify refuses to
let it fall back below the level. The other files are *legacy*: they are
recorded in the certificate and the build reports them; they build only
while a person authorizes them (see authorization.py). The share of
migrated files is the coverage, and the project can require a minimum
coverage that is raised over time.
"""
from dataclasses import dataclass

from .constants import PERCENT
from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD 1AE7-31C2-DE24-0887
@dataclass
class Policy:
    """What the build requires of a project and its certificate."""

    min_level: str = ""
    migration: bool = False
    min_coverage: float = 0

    # uses-cert: stamp GOLD 39F2-3144-739D-EFA5
    @classmethod
    def of(cls, project, min_level=None):
        """Policy of a project; min_level overrides the configured one."""
        return cls(min_level or project.min_level, project.migrating,
                   project.migration_min_coverage)

    # uses-cert: stamp GOLD 1EFF-425B-0DFB-85FB
    def wanted(self, levels):
        """Level a file needs to count as migrated."""
        return self.min_level or (levels[-1] if levels else NOT_CERTIFIED)


# uses-cert: stamp GOLD 9906-9766-DD75-3954
def at_level(level, wanted, levels):
    """True when level is at least as good as wanted."""
    order = list(levels) + [NOT_CERTIFIED]
    return order.index(level) <= order.index(wanted)


# uses-cert: stamp GOLD 9DC2-7D8E-B96A-89BF
def migrated(data, policy):
    """Paths of the certificate's files that reached the wanted level."""
    levels = data["levels"]
    wanted = policy.wanted(levels)
    return {f["path"] for f in data["files"]
            if at_level(f["level"], wanted, levels)}


# uses-cert: stamp GOLD 7FA8-E6B2-DF23-D977
def regressions(previous, current, policy):
    """Files migrated in the previous certificate that are now below
    the level, or no longer analysable, as 'path (level)'."""
    now = {f["path"]: f["level"] for f in current["files"]}
    now.update({path: "failed" for path in current["failures"]})
    done = migrated(current, policy)
    return sorted(f"{path} ({now[path]})"
                  for path in migrated(previous, policy)
                  if path in now and path not in done)


# uses-cert: stamp GOLD EE06-A541-2CEB-922C
def coverage(done, total):
    """Percentage of migrated source files."""
    return PERCENT * done / total if total else PERCENT


# uses-cert: stamp GOLD E7A4-CC22-9B48-FDC0
def coverage_note(done, total, policy, wanted):
    """One line on the progress of the migration."""
    required = (f", required {policy.min_coverage:g}%"
                if policy.min_coverage else "")
    return (f"migration: {done} of {total} source files at {wanted} or "
            f"better ({coverage(done, total):.0f}%{required}); the others "
            f"build only when authorized")
