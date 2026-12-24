# uses-cert: stamp-file GOLD BAC0-EA98-D732-6916
"""Data structures shared by the certifier."""
from dataclasses import dataclass, field
from typing import Any, Optional

from .comparison import passes
from .constants import FULL_SCORE

NOT_CERTIFIED = "none"


# uses-cert: stamp GOLD 262B-F097-800A-D764
# uses-cert: ignore[CC-008] fields mirror the YAML rule format
@dataclass
class Rule:
    """A rule read from a YAML ruleset."""

    id: str
    name: str
    title: str
    scope: str
    metric: str
    operator: str
    threshold: Any
    severity: str
    ruleset: str = ""
    applies_to: str = "all"
    languages: Optional[list] = None
    enabled: bool = True
    source: str = ""
    rationale: str = ""
    signature_rule: bool = False
    transition: Optional[Any] = None

    # uses-cert: stamp GOLD 1AF4-16DE-FCCF-890A
    def meets_previous_threshold(self, entity):
        """True when the element meets the threshold the rule had before
        its transition, or when the rule is new and had none."""
        previous = self.transition.previous_threshold
        return previous is None or passes(
            self.operator, entity.metrics[self.metric], previous)


# uses-cert: stamp GOLD 4D44-7C4A-F532-9AF2
# uses-cert: ignore[CC-008] read-only record, one field per column
@dataclass
class Violation:
    """A rule an element does not satisfy."""

    rule_id: str
    severity: str
    title: str
    metric: str
    value: Any
    threshold: Any
    operator: str
    line: int
    suppressed: bool = False
    deprecated_until: str = ""

    # uses-cert: stamp GOLD DB24-7FEF-9871-D396
    @property
    def counts(self):
        """True when the violation lowers the score and the level: it is
        neither suppressed nor in the grace period of its rule."""
        return not (self.suppressed or self.deprecated_until)


# uses-cert: stamp GOLD 326E-C440-516D-66D0
# uses-cert: ignore[CC-008] data holder for the certificate
@dataclass
class Entity:
    """A stampable element: function, class or source file.

    Line numbers refer to the source with stamp lines removed.
    first_line includes decorators; start_line is the definition line.
    A synthetic class is rebuilt from method names and has no declaration
    of its own in the source. external_signature is set on a function
    whose signature an external framework imposes (see signatures.py).
    """

    kind: str
    name: str
    qualname: str
    language: str
    path: str
    first_line: int
    start_line: int
    end_line: int
    source_hash: str
    metrics: dict = field(default_factory=dict)
    children: list = field(default_factory=list)
    suppressions: set = field(default_factory=set)
    violations: list = field(default_factory=list)
    score: int = FULL_SCORE
    level: str = NOT_CERTIFIED
    stamp: str = ""
    synthetic: bool = False
    body_hash: str = ""
    external_signature: Any = None

    # uses-cert: stamp GOLD 3833-A0EF-796D-6129
    @property
    def is_public(self):
        """True when the is_public metric says so, when an analyser measured
        it (C++ declarations in headers). Otherwise, true when the name does
        not start with an underscore."""
        return self.metrics.get("is_public", not self.name.startswith("_"))

    # uses-cert: stamp GOLD 71B0-944F-778A-A7A3
    def identity(self):
        """(path, kind, qualname): what names the element in a project,
        whatever its code."""
        return self.path, self.kind, self.qualname

    # uses-cert: stamp GOLD 5988-3999-34DB-76B9
    @property
    def stamp_line(self):
        """Line of the element's inline stamp: 0 for the file stamp."""
        return 0 if self.kind == "module" else self.first_line

    # uses-cert: stamp GOLD 5DC9-1CB1-941F-8CB6
    def walk(self):
        """Yield the element and all of its descendants."""
        yield self
        for child in self.children:
            yield from child.walk()
