# uses-cert: stamp-file GOLD C114-6262-58D5-0968
"""Score, level and stamp code of every element."""
from collections import Counter

from .constants import FULL_SCORE
from .model import NOT_CERTIFIED


# uses-cert: stamp GOLD EF40-EB46-026C-B7C5
class Scorer:
    """Assigns scores, levels and stamps according to certification.yaml."""

    # uses-cert: stamp GOLD 7C20-CC7D-8BED-B197
    def __init__(self, certification, rules_digest, signer):
        self.certification = certification
        self.rules_digest = rules_digest
        self.signer = signer

    # uses-cert: stamp GOLD D505-D8E2-0CA8-9A5F
    @property
    def levels(self):
        """Level definitions, best first."""
        return self.certification.get("levels", [])

    # uses-cert: stamp GOLD BCDE-D404-4C6B-F85B
    def order(self, level_id):
        """Rank of the level: lower is better."""
        ids = [level["id"] for level in self.levels]
        return ids.index(level_id) if level_id in ids else len(ids)

    # uses-cert: stamp GOLD E8F2-1697-0783-B8A1
    def worst(self, levels):
        """The worst level of a list."""
        return max(levels, key=self.order)

    # uses-cert: stamp GOLD 65CF-7744-F515-2922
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

    # uses-cert: stamp GOLD 364C-D61E-F154-3F25
    def _score(self, violations):
        """Points left after penalties, never below zero."""
        scoring = self.certification.get("scoring", {})
        penalties = scoring.get("penalties", {})
        lost = sum(penalties.get(v.severity, 0) for v in violations)
        return max(scoring.get("start", FULL_SCORE) - lost, 0)

    # uses-cert: stamp GOLD 7AFC-ECAB-8880-8DD5
    def _level(self, score, violations):
        """First level satisfied by the score and the violations."""
        counts = Counter(v.severity for v in violations)
        for level in self.levels:
            if self._satisfies(level, score, counts):
                return level["id"]
        return NOT_CERTIFIED

    # uses-cert: stamp GOLD 49C7-4F85-1D8D-42B9
    @staticmethod
    def _satisfies(level, score, counts):
        """True when the element is within the level's limits."""
        limits = {"error": "max_errors", "warning": "max_warnings",
                  "info": "max_infos"}
        within = all(counts[sev] <= level.get(key, counts[sev])
                     for sev, key in limits.items())
        return within and score >= level.get("min_score", 0)

    # uses-cert: stamp GOLD 14D9-5A19-BC82-809F
    def label(self, level_id):
        """Readable label of the level."""
        for level in self.levels:
            if level["id"] == level_id:
                return level.get("label", level_id)
        return "Not certified"
