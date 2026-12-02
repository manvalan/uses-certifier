# uses-cert: stamp-file GOLD CA15-B654-3E09-0EA8
"""Score, level and stamp code of every element."""
from collections import Counter

from .constants import FULL_SCORE
from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD F334-5944-C125-E38B
class Scorer:
    """Assigns scores, levels and stamps according to certification.yaml."""

    # uses-cert: stamp GOLD 73FF-C4E3-9D8C-5452
    def __init__(self, certification, rules_digest, signer):
        self.certification = certification
        self.rules_digest = rules_digest
        self.signer = signer

    # uses-cert: stamp GOLD 122B-47D6-62FE-62FB
    @property
    def levels(self):
        """Level definitions, best first."""
        return self.certification.get("levels", [])

    # uses-cert: stamp GOLD 520C-D440-A0C9-8277
    def order(self, level_id):
        """Rank of the level: lower is better."""
        ids = [level["id"] for level in self.levels]
        return ids.index(level_id) if level_id in ids else len(ids)

    # uses-cert: stamp GOLD BB36-E581-B3FC-1A18
    def worst(self, levels):
        """The worst level of a list."""
        return max(levels, key=self.order)

    # uses-cert: stamp GOLD 68FE-ABDD-E310-BD23
    def score_tree(self, entity):
        """Stamp the element after stamping its children."""
        for child in entity.children:
            self.score_tree(child)
        active = [v for v in entity.violations if not v.suppressed]
        entity.score = self._score(active)
        own = self._level(entity.score, active)
        entity.level = self.worst([own] + [c.level for c in entity.children])
        entity.stamp = self.signer.stamp(
            entity, self.rules_digest, entity.level)

    # uses-cert: stamp GOLD 2BD4-A5F1-406D-9C98
    def _score(self, violations):
        """Points left after penalties, never below zero."""
        scoring = self.certification.get("scoring", {})
        penalties = scoring.get("penalties", {})
        lost = sum(penalties.get(v.severity, 0) for v in violations)
        return max(scoring.get("start", FULL_SCORE) - lost, 0)

    # uses-cert: stamp GOLD C338-CBE8-D111-4FDE
    def _level(self, score, violations):
        """First level satisfied by the score and the violations."""
        counts = Counter(v.severity for v in violations)
        for level in self.levels:
            if self._satisfies(level, score, counts):
                return level["id"]
        return NOT_CERTIFIED

    # uses-cert: stamp GOLD A860-E93D-98B9-16FD
    @staticmethod
    def _satisfies(level, score, counts):
        """True when the element is within the level's limits."""
        limits = {"error": "max_errors", "warning": "max_warnings",
                  "info": "max_infos"}
        within = all(counts[sev] <= level.get(key, counts[sev])
                     for sev, key in limits.items())
        return within and score >= level.get("min_score", 0)

    # uses-cert: stamp GOLD F692-D4E2-FF4C-82C6
    def label(self, level_id):
        """Readable label of the level."""
        for level in self.levels:
            if level["id"] == level_id:
                return level.get("label", level_id)
        return "Not certified"
