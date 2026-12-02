# uses-cert: stamp-file GOLD 4027-93E8-84A5-43BE
"""Score, level and stamp code of every element."""
from collections import Counter

from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD EF58-2202-4603-49B5
class Scorer:
    """Assigns scores, levels and stamps according to certification.yaml."""

    # uses-cert: stamp GOLD E7E7-B99B-D857-1188
    def __init__(self, certification, rules_digest, signer):
        self.certification = certification
        self.rules_digest = rules_digest
        self.signer = signer

    # uses-cert: stamp GOLD 0143-D2D5-CB8D-9C7B
    @property
    def levels(self):
        """Level definitions, best first."""
        return self.certification.get("levels", [])

    # uses-cert: stamp GOLD 0FB4-A22B-9629-C1AE
    def order(self, level_id):
        """Rank of the level: lower is better."""
        ids = [level["id"] for level in self.levels]
        return ids.index(level_id) if level_id in ids else len(ids)

    # uses-cert: stamp GOLD CA65-CD12-76FF-3E49
    def worst(self, levels):
        """The worst level of a list."""
        return max(levels, key=self.order)

    # uses-cert: stamp GOLD D0F8-BEFF-91F6-390C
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

    # uses-cert: stamp GOLD D3E5-E958-7C07-344C
    def _score(self, violations):
        """Points left after penalties, never below zero."""
        scoring = self.certification.get("scoring", {})
        penalties = scoring.get("penalties", {})
        lost = sum(penalties.get(v.severity, 0) for v in violations)
        return max(scoring.get("start", 100) - lost, 0)

    # uses-cert: stamp GOLD EE0A-AF93-6CBC-8930
    def _level(self, score, violations):
        """First level satisfied by the score and the violations."""
        counts = Counter(v.severity for v in violations)
        for level in self.levels:
            if self._satisfies(level, score, counts):
                return level["id"]
        return NOT_CERTIFIED

    # uses-cert: stamp GOLD 01A5-C5CB-3FF2-6425
    @staticmethod
    def _satisfies(level, score, counts):
        """True when the element is within the level's limits."""
        limits = {"error": "max_errors", "warning": "max_warnings",
                  "info": "max_infos"}
        within = all(counts[sev] <= level.get(key, counts[sev])
                     for sev, key in limits.items())
        return within and score >= level.get("min_score", 0)

    # uses-cert: stamp GOLD 5D37-953A-DCE0-47BA
    def label(self, level_id):
        """Readable label of the level."""
        for level in self.levels:
            if level["id"] == level_id:
                return level.get("label", level_id)
        return "Not certified"
