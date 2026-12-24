# uses-cert: stamp-file GOLD BA33-C6C1-DB98-F3C9
"""Score, level and stamp code of every element."""
from collections import Counter

from .constants import FULL_SCORE
from .model import NOT_CERTIFIED

LIMITS = {"error": "max_errors", "warning": "max_warnings",
          "info": "max_infos"}


# uses-cert: stamp GOLD B203-94EE-9FB0-D8A4
class Ladder:
    """The levels of certification.yaml, best first, and their limits."""

    # uses-cert: stamp GOLD 63D5-4758-E64C-7BC9
    def __init__(self, certification):
        self.levels = certification.get("levels", [])

    # uses-cert: stamp GOLD B75F-6064-5336-B9D2
    def order(self, level_id):
        """Rank of the level: lower is better."""
        ids = [level["id"] for level in self.levels]
        return ids.index(level_id) if level_id in ids else len(ids)

    # uses-cert: stamp GOLD 1E27-3CE8-D1D7-4381
    def worst(self, levels):
        """The worst level of a list."""
        return max(levels, key=self.order)

    # uses-cert: stamp GOLD 1751-575A-0D0E-8A7A
    def level_of(self, score, violations):
        """First level satisfied by the score and the violations."""
        counts = Counter(v.severity for v in violations)
        for level in self.levels:
            if _satisfies(level, score, counts):
                return level["id"]
        return NOT_CERTIFIED

    # uses-cert: stamp GOLD 1446-3157-109A-E5DD
    def label(self, level_id):
        """Readable label of the level."""
        for level in self.levels:
            if level["id"] == level_id:
                return level.get("label", level_id)
        return "Not certified"


# uses-cert: stamp GOLD 1D02-E0A1-1542-0B42
def _satisfies(level, score, counts):
    """True when the element is within the level's limits."""
    within = all(counts[sev] <= level.get(key, counts[sev])
                 for sev, key in LIMITS.items())
    return within and score >= level.get("min_score", 0)


# uses-cert: stamp GOLD 79C7-2C9C-B058-6604
class Scorer:
    """Assigns scores, levels and stamps according to certification.yaml.

    Suppressed violations and violations in the grace period of their
    rule are reported but do not count.
    """

    # uses-cert: stamp GOLD B446-9E11-29BE-7B39
    def __init__(self, certification, rules_digest, signer):
        self.ladder = Ladder(certification)
        self.scoring = certification.get("scoring", {})
        self.rules_digest = rules_digest
        self.signer = signer

    # uses-cert: stamp GOLD 8B78-7488-D284-177C
    def score_tree(self, entity):
        """Stamp the element after stamping its children."""
        for child in entity.children:
            self.score_tree(child)
        active = [v for v in entity.violations if v.counts]
        entity.score = self._score(active)
        own = self.ladder.level_of(entity.score, active)
        entity.level = self.ladder.worst(
            [own] + [c.level for c in entity.children])
        entity.stamp = self.signer.stamp(
            entity, self.rules_digest, entity.level)

    # uses-cert: stamp GOLD 9827-103A-7681-C23F
    def _score(self, violations):
        """Points left after penalties, never below zero."""
        penalties = self.scoring.get("penalties", {})
        lost = sum(penalties.get(v.severity, 0) for v in violations)
        return max(self.scoring.get("start", FULL_SCORE) - lost, 0)
