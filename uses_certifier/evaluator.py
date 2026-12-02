# uses-cert: stamp-file GOLD B696-65FD-AE2E-418E
"""Application of the rules to the analysed elements."""
import operator

from . import suppressions
from .model import Violation

OPERATORS = {
    "<=": operator.le, "<": operator.lt, ">=": operator.ge,
    ">": operator.gt, "==": operator.eq, "!=": operator.ne,
}


# uses-cert: stamp GOLD 6AE3-3AB3-4389-1F94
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


# uses-cert: stamp GOLD 2B9D-360C-5D6D-8079
def _applies(rule, entity):
    """True when the rule concerns this element."""
    if rule.scope != entity.kind or rule.metric not in entity.metrics:
        return False
    if rule.languages and entity.language not in rule.languages:
        return False
    return rule.applies_to != "public" or entity.is_public


# uses-cert: stamp GOLD 61ED-B52D-3526-9910
def _passes(rule, value):
    """True when the measured value meets the threshold."""
    return OPERATORS[rule.operator](value, rule.threshold)


# uses-cert: stamp GOLD 084F-7973-D7AB-EFA2
def _violation(rule, entity, suppressed):
    """Violation of the rule by the element."""
    return Violation(
        rule_id=rule.id, severity=rule.severity, title=rule.title,
        metric=rule.metric, value=entity.metrics[rule.metric],
        threshold=rule.threshold, operator=rule.operator,
        line=entity.start_line,
        suppressed=suppressions.is_suppressed(rule.id, suppressed),
    )
