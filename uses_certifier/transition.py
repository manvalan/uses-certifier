# uses-cert: stamp-file GOLD 2607-CB6E-8177-E077
"""Grace periods of stricter or new rules (the `transition` of a rule).

A rule of uses-rules may carry a transition decided by a person:

    transition:
      previous_threshold: 12     # absent for a rule that is new
      until: "2027-03-01"
      decided_by: Michele (2026-12-24)

Until 00:00 UTC of `until`, an element that was at the best level in the
project's previous certificate, and whose code has not changed since,
keeps its level: a violation of the rule is reported as DEPRECATED
instead of counting, provided the element meets `previous_threshold`
when there is one. New or changed code, and code that was below the best
level, meets `threshold` at once. From `until` on the rule applies to
every element, and the build check fails on the elements the certificate
lists as deprecated even when nothing was certified again.
"""
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .certificate import read, walk
from .comparison import passes


# uses-cert: stamp GOLD 0677-2F34-989A-A81A
class TransitionError(ValueError):
    """A transition that cannot be read."""


# uses-cert: stamp GOLD E358-8194-B19E-DB48
@dataclass(frozen=True)
class Transition:
    """Grace period of a rule that became stricter or is new."""

    until: date
    previous_threshold: Optional[Any] = None
    decided_by: str = ""

    # uses-cert: stamp GOLD 5DE4-1E33-F7F3-6533
    @classmethod
    def parse(cls, raw, rule_id):
        """Transition of a rule from its YAML mapping; TransitionError
        when `until` is missing or not a YYYY-MM-DD date."""
        if not isinstance(raw, dict) or "until" not in raw:
            raise TransitionError(f"rule {rule_id}: transition needs "
                                  "'until' (YYYY-MM-DD)")
        return cls(_date(raw["until"], rule_id),
                   raw.get("previous_threshold"),
                   str(raw.get("decided_by") or ""))

    # uses-cert: stamp GOLD 1A0F-08C0-4D13-1934
    def as_yaml(self):
        """The fields as written in the ruleset, for the rules digest."""
        return {"until": self.until.isoformat(),
                "previous_threshold": self.previous_threshold,
                "decided_by": self.decided_by}

    # uses-cert: stamp GOLD AF28-D05C-314D-D1C6
    def is_open(self, today):
        """True before 00:00 UTC of the day the grace period ends."""
        return today < self.until


# uses-cert: stamp GOLD A50A-20CC-6B5C-98BC
def _date(value, rule_id):
    """A date from YAML (a date or a YYYY-MM-DD string)."""
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise TransitionError(f"rule {rule_id}: transition until must be "
                              f"a date (YYYY-MM-DD), not {value!r}") from exc


# uses-cert: stamp GOLD 5933-E506-57A0-0106
def today_utc():
    """The current date in UTC, the time zone of every grace period."""
    return datetime.now(timezone.utc).date()


# uses-cert: stamp GOLD F236-263F-66AF-5CBD
class Grace:
    """Which elements keep, for now, the level of the previous rules."""

    # uses-cert: stamp GOLD DB5B-C5A6-0253-EB49
    def __init__(self, previous, today):
        self.unchanged_best = _best_fingerprints(previous)
        self.today = today

    # uses-cert: stamp GOLD E9DD-2160-40D1-4030
    def deadline(self, rule, entity):
        """The date by which the element must meet the rule, or None when
        the rule applies to it now."""
        transition = rule.transition
        if transition is None or not transition.is_open(self.today):
            return None
        if not self._was_best(entity):
            return None
        previous = transition.previous_threshold
        value = entity.metrics[rule.metric]
        if previous is not None and not passes(rule.operator, value,
                                               previous):
            return None
        return transition.until

    # uses-cert: stamp GOLD 828E-C651-5E98-A943
    def _was_best(self, entity):
        """True when the element had the best level in the previous
        certificate and its code has not changed since."""
        key = (entity.path, entity.kind, entity.qualname)
        return self.unchanged_best.get(key) == entity.source_hash


# uses-cert: stamp GOLD 1453-80C3-9513-27E5
def _best_fingerprints(previous):
    """Fingerprint of every element at the best level of a certificate,
    by (path, kind, name)."""
    if not previous or not previous.get("levels"):
        return {}
    best = previous["levels"][0]
    return {(item["path"], item["kind"], item["name"]): item["sha256"]
            for entry in previous.get("files", []) for item in walk(entry)
            if item["level"] == best}


NO_GRACE = Grace(None, date.min)


# uses-cert: stamp GOLD 3B5F-B2FA-A0B3-AE4A
def load(path, today):
    """Grace given by the project's certificate at path on today: none
    when there is no certificate yet."""
    if not path or not Path(path).is_file():
        return NO_GRACE
    return Grace(read(path), today)


# uses-cert: stamp GOLD E6EA-15D3-9C25-4880
def report(result, data, today):
    """Note the open grace periods of a certificate and record the
    expired ones as problems of the build check."""
    for item in data.get("deprecated", []):
        name = f"{item['path']}:{item['name']} ({item['rule']}"
        if date.fromisoformat(item["until"]) <= today:
            result.add("grace_expired",
                       f"{name}, grace period ended on {item['until']})")
        else:
            result.notes.append(f"DEPRECATED {name}): must be fixed by "
                                f"{item['until']}")
