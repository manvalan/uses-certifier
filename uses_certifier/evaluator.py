# uses-cert: stamp-file GOLD 970E-78A5-8B3B-9B95
"""Application of the rules to the analysed elements."""
import operator

from . import suppressions
from .model import Violation

OPERATORS = {
    "<=": operator.le, "<": operator.lt, ">=": operator.ge,
    ">": operator.gt, "==": operator.eq, "!=": operator.ne,
}


# uses-cert: stamp GOLD 40D3-1AE1-EF4B-0020
def evaluate(module, rules):
    """Compute the violations of every element of a source file."""
    file_wide = module.suppressions
    for entity in module.walk():
        suppressed = entity.suppressions | file_wide
        entity.violations = [
            _violation(rule, entity, suppressed)
            for rule in rules if _applies(rule, entity)
            and not _passes(rule, entity.metrics[rule.metric])
        ]


# uses-cert: stamp GOLD 93FE-3B54-E232-AAA6
def _applies(rule, entity):
    """True when the rule concerns this element."""
    if rule.scope != entity.kind or rule.metric not in entity.metrics:
        return False
    if rule.languages and entity.language not in rule.languages:
        return False
    return rule.applies_to != "public" or entity.is_public


# uses-cert: stamp GOLD 7F62-2A61-5E13-9D38
def _passes(rule, value):
    """True when the measured value meets the threshold."""
    return OPERATORS[rule.operator](value, rule.threshold)


# uses-cert: stamp GOLD A9E3-4E8E-42DC-8ACC
def _violation(rule, entity, suppressed):
    """Violation of the rule by the element."""
    return Violation(
        rule_id=rule.id, severity=rule.severity, title=rule.title,
        metric=rule.metric, value=entity.metrics[rule.metric],
        threshold=rule.threshold, operator=rule.operator,
        line=entity.start_line,
        suppressed=suppressions.is_suppressed(rule.id, suppressed),
    )
