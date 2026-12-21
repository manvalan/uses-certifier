# uses-cert: stamp-file GOLD 01CF-FEF0-0FF0-1C46
"""Score, level and stamp code of every element."""
from collections import Counter

from .constants import FULL_SCORE
from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD 96B4-79BA-EA0D-70CB
class Scorer:
    """Assigns scores, levels and stamps according to certification.yaml."""

    # uses-cert: stamp GOLD 5242-2CAB-85E9-8B1F
    def __init__(self, certification, rules_digest, signer):
        self.certification = certification
        self.rules_digest = rules_digest
        self.signer = signer

    # uses-cert: stamp GOLD 812F-43FF-230F-BDAB
    @property
    def levels(self):
        """Level definitions, best first."""
        return self.certification.get("levels", [])

    # uses-cert: stamp GOLD 5CE1-0744-55AB-0B7C
    def order(self, level_id):
        """Rank of the level: lower is better."""
        ids = [level["id"] for level in self.levels]
        return ids.index(level_id) if level_id in ids else len(ids)

    # uses-cert: stamp GOLD 882E-D70A-2E39-4ACB
    def worst(self, levels):
        """The worst level of a list."""
        return max(levels, key=self.order)

    # uses-cert: stamp GOLD 6DA9-C7B3-A71A-648A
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

    # uses-cert: stamp GOLD F3D9-21A2-A6CE-03CD
    def _score(self, violations):
        """Points left after penalties, never below zero."""
        scoring = self.certification.get("scoring", {})
        penalties = scoring.get("penalties", {})
        lost = sum(penalties.get(v.severity, 0) for v in violations)
        return max(scoring.get("start", FULL_SCORE) - lost, 0)

    # uses-cert: stamp GOLD 1046-1298-3930-3C6C
    def _level(self, score, violations):
        """First level satisfied by the score and the violations."""
        counts = Counter(v.severity for v in violations)
        for level in self.levels:
            if self._satisfies(level, score, counts):
                return level["id"]
        return NOT_CERTIFIED

    # uses-cert: stamp GOLD F2EC-F30D-0BBE-15B7
    @staticmethod
    def _satisfies(level, score, counts):
        """True when the element is within the level's limits."""
        limits = {"error": "max_errors", "warning": "max_warnings",
                  "info": "max_infos"}
        within = all(counts[sev] <= level.get(key, counts[sev])
                     for sev, key in limits.items())
        return within and score >= level.get("min_score", 0)

    # uses-cert: stamp GOLD D94F-429A-5611-B829
    def label(self, level_id):
        """Readable label of the level."""
        for level in self.levels:
            if level["id"] == level_id:
                return level.get("label", level_id)
        return "Not certified"
