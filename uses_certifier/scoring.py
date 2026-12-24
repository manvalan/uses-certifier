# uses-cert: stamp-file GOLD 8C64-B128-DD97-DF28
"""Score, level and stamp code of every element."""
from collections import Counter

from .constants import FULL_SCORE
from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD 1493-ABF4-3C73-5928
class Scorer:
    """Assigns scores, levels and stamps according to certification.yaml."""

    # uses-cert: stamp GOLD 3728-D570-B55E-A8E6
    def __init__(self, certification, rules_digest, signer):
        self.certification = certification
        self.rules_digest = rules_digest
        self.signer = signer

    # uses-cert: stamp GOLD DF77-1B6C-6060-4752
    @property
    def levels(self):
        """Level definitions, best first."""
        return self.certification.get("levels", [])

    # uses-cert: stamp GOLD F031-7680-5B46-16F2
    def order(self, level_id):
        """Rank of the level: lower is better."""
        ids = [level["id"] for level in self.levels]
        return ids.index(level_id) if level_id in ids else len(ids)

    # uses-cert: stamp GOLD B86D-658D-F5D5-24AA
    def worst(self, levels):
        """The worst level of a list."""
        return max(levels, key=self.order)

    # uses-cert: stamp GOLD CD67-8AC7-5C89-D9DE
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

    # uses-cert: stamp GOLD A174-A95A-5954-96C0
    def _score(self, violations):
        """Points left after penalties, never below zero."""
        scoring = self.certification.get("scoring", {})
        penalties = scoring.get("penalties", {})
        lost = sum(penalties.get(v.severity, 0) for v in violations)
        return max(scoring.get("start", FULL_SCORE) - lost, 0)

    # uses-cert: stamp GOLD 7843-4107-C3BD-ED31
    def _level(self, score, violations):
        """First level satisfied by the score and the violations."""
        counts = Counter(v.severity for v in violations)
        for level in self.levels:
            if self._satisfies(level, score, counts):
                return level["id"]
        return NOT_CERTIFIED

    # uses-cert: stamp GOLD FF79-3540-C2F4-A6DC
    @staticmethod
    def _satisfies(level, score, counts):
        """True when the element is within the level's limits."""
        limits = {"error": "max_errors", "warning": "max_warnings",
                  "info": "max_infos"}
        within = all(counts[sev] <= level.get(key, counts[sev])
                     for sev, key in limits.items())
        return within and score >= level.get("min_score", 0)

    # uses-cert: stamp GOLD C5A1-205F-9AB3-ECB9
    def label(self, level_id):
        """Readable label of the level."""
        for level in self.levels:
            if level["id"] == level_id:
                return level.get("label", level_id)
        return "Not certified"
