# uses-cert: stamp-file GOLD 9797-44F9-7EB7-99AC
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

from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD 5E91-A3F6-2527-0C75
@dataclass
class Policy:
    """What the build requires of a project and its certificate."""

    min_level: str = ""
    migration: bool = False
    min_coverage: float = 0

    # uses-cert: stamp GOLD ACD5-9506-C142-EE44
    @classmethod
    def of(cls, project, min_level=None):
        """Policy of a project; min_level overrides the configured one."""
        return cls(min_level or project.min_level, project.migrating,
                   project.migration_min_coverage)

    # uses-cert: stamp GOLD BDA4-E901-13C2-94CE
    def wanted(self, levels):
        """Level a file needs to count as migrated."""
        return self.min_level or (levels[-1] if levels else NOT_CERTIFIED)


# uses-cert: stamp GOLD FE24-3B67-BF06-B52B
def at_level(level, wanted, levels):
    """True when level is at least as good as wanted."""
    order = list(levels) + [NOT_CERTIFIED]
    return order.index(level) <= order.index(wanted)


# uses-cert: stamp GOLD 606C-9C50-0BFB-ED36
def migrated(data, policy):
    """Paths of the certificate's files that reached the wanted level."""
    levels = data["levels"]
    wanted = policy.wanted(levels)
    return {f["path"] for f in data["files"]
            if at_level(f["level"], wanted, levels)}


# uses-cert: stamp GOLD 54F8-950D-3BF7-607C
def regressions(previous, current, policy):
    """Files migrated in the previous certificate that are now below
    the level, or no longer analysable, as 'path (level)'."""
    now = {f["path"]: f["level"] for f in current["files"]}
    now.update({path: "failed" for path in current["failures"]})
    done = migrated(current, policy)
    return sorted(f"{path} ({now[path]})"
                  for path in migrated(previous, policy)
                  if path in now and path not in done)


# uses-cert: stamp GOLD 9F6A-0023-E479-FDE1
def coverage(done, total):
    """Percentage of migrated source files."""
    return 100.0 * done / total if total else 100.0


# uses-cert: stamp GOLD DB80-1B5F-34C1-3196
def coverage_note(done, total, policy, wanted):
    """One line on the progress of the migration."""
    required = (f", required {policy.min_coverage:g}%"
                if policy.min_coverage else "")
    return (f"migration: {done} of {total} source files at {wanted} or "
            f"better ({coverage(done, total):.0f}%{required}); the others "
            f"build only when authorized")
