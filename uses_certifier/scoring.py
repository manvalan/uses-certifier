# uses-cert: stamp-file GOLD 170D-F6A2-D976-387D
"""Score, level and stamp code of every element."""
from collections import Counter

from .constants import FULL_SCORE
from .model import NOT_CERTIFIED

LIMITS = {"error": "max_errors", "warning": "max_warnings",
          "info": "max_infos"}


# uses-cert: stamp GOLD 4574-7677-0811-3118
class Ladder:
    """The levels of certification.yaml, best first, and their limits."""

    # uses-cert: stamp GOLD 0C2B-08D5-DB24-622E
    def __init__(self, certification):
        self.levels = certification.get("levels", [])

    # uses-cert: stamp GOLD BB6F-FF01-06A3-E341
    def order(self, level_id):
        """Rank of the level: lower is better."""
        ids = [level["id"] for level in self.levels]
        return ids.index(level_id) if level_id in ids else len(ids)

    # uses-cert: stamp GOLD F4A5-245B-227E-74B9
    def worst(self, levels):
        """The worst level of a list."""
        return max(levels, key=self.order)

    # uses-cert: stamp GOLD 3D05-357C-F4DE-0D40
    def level_of(self, score, violations):
        """First level satisfied by the score and the violations."""
        counts = Counter(v.severity for v in violations)
        for level in self.levels:
            if _satisfies(level, score, counts):
                return level["id"]
        return NOT_CERTIFIED

    # uses-cert: stamp GOLD CC7C-8A38-3E4B-98CF
    def label(self, level_id):
        """Readable label of the level."""
        for level in self.levels:
            if level["id"] == level_id:
                return level.get("label", level_id)
        return "Not certified"


# uses-cert: stamp GOLD 4ED0-DA90-0571-C9D7
def _satisfies(level, score, counts):
    """True when the element is within the level's limits."""
    within = all(counts[sev] <= level.get(key, counts[sev])
                 for sev, key in LIMITS.items())
    return within and score >= level.get("min_score", 0)


# uses-cert: stamp GOLD 86FB-29F5-C255-1C42
class Scorer:
    """Assigns scores, levels and stamps according to certification.yaml.

    Suppressed violations and violations in the grace period of their
    rule are reported but do not count.
    """

    # uses-cert: stamp GOLD DD92-23A2-F13A-29C9
    def __init__(self, certification, rules_digest, signer):
        self.ladder = Ladder(certification)
        self.scoring = certification.get("scoring", {})
        self.rules_digest = rules_digest
        self.signer = signer

    # uses-cert: stamp GOLD 3BBF-5FB9-15E3-F5E7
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

    # uses-cert: stamp GOLD 46F1-E82E-ACF3-47F5
    def _score(self, violations):
        """Points left after penalties, never below zero."""
        penalties = self.scoring.get("penalties", {})
        lost = sum(penalties.get(v.severity, 0) for v in violations)
        return max(self.scoring.get("start", FULL_SCORE) - lost, 0)
