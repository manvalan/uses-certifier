# uses-cert: stamp-file GOLD 6A91-67DB-FED1-0E5A
"""Score, level and stamp code of every element."""
from collections import Counter

from .constants import FULL_SCORE
from .model import NOT_CERTIFIED

LIMITS = {"error": "max_errors", "warning": "max_warnings",
          "info": "max_infos"}


# uses-cert: stamp GOLD AC83-186B-F737-1ED5
class Ladder:
    """The levels of certification.yaml, best first, and their limits."""

    # uses-cert: stamp GOLD E915-9C7B-5565-059A
    def __init__(self, certification):
        self.levels = certification.get("levels", [])

    # uses-cert: stamp GOLD D049-A60A-C759-5A03
    def order(self, level_id):
        """Rank of the level: lower is better."""
        ids = [level["id"] for level in self.levels]
        return ids.index(level_id) if level_id in ids else len(ids)

    # uses-cert: stamp GOLD 854C-433A-C732-2162
    def worst(self, levels):
        """The worst level of a list."""
        return max(levels, key=self.order)

    # uses-cert: stamp GOLD AA42-1482-BE1A-089D
    def level_of(self, score, violations):
        """First level satisfied by the score and the violations."""
        counts = Counter(v.severity for v in violations)
        for level in self.levels:
            if _satisfies(level, score, counts):
                return level["id"]
        return NOT_CERTIFIED

    # uses-cert: stamp GOLD 925B-948C-84C1-99FB
    def label(self, level_id):
        """Readable label of the level."""
        for level in self.levels:
            if level["id"] == level_id:
                return level.get("label", level_id)
        return "Not certified"


# uses-cert: stamp GOLD D68D-14A7-29FC-984C
def _satisfies(level, score, counts):
    """True when the element is within the level's limits."""
    within = all(counts[sev] <= level.get(key, counts[sev])
                 for sev, key in LIMITS.items())
    return within and score >= level.get("min_score", 0)


# uses-cert: stamp GOLD 0FD0-768E-A801-1EDD
class Scorer:
    """Assigns scores, levels and stamps according to certification.yaml.

    Suppressed violations and violations in the grace period of their
    rule are reported but do not count.
    """

    # uses-cert: stamp GOLD ADEC-E8C8-7E64-0F75
    def __init__(self, certification, rules_digest, signer):
        self.ladder = Ladder(certification)
        self.scoring = certification.get("scoring", {})
        self.rules_digest = rules_digest
        self.signer = signer

    # uses-cert: stamp GOLD 3782-B298-965D-12AF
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

    # uses-cert: stamp GOLD 127E-798C-00F5-63E4
    def _score(self, violations):
        """Points left after penalties, never below zero."""
        penalties = self.scoring.get("penalties", {})
        lost = sum(penalties.get(v.severity, 0) for v in violations)
        return max(self.scoring.get("start", FULL_SCORE) - lost, 0)
