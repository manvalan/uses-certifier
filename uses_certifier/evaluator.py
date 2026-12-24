# uses-cert: stamp-file GOLD 526C-B249-9469-4E18
"""Application of the rules to the analysed elements."""
import operator

from . import suppressions
from .model import Violation

OPERATORS = {
    "<=": operator.le, "<": operator.lt, ">=": operator.ge,
    ">": operator.gt, "==": operator.eq, "!=": operator.ne,
}


# uses-cert: stamp GOLD A749-AC81-001C-FD5D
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


# uses-cert: stamp GOLD E66D-18ED-B94F-163C
def _applies(rule, entity):
    """True when the rule concerns this element and is not waived."""
    return _concerns(rule, entity) and not _waived(rule, entity)


# uses-cert: stamp GOLD 2BFC-449E-7BBB-13F4
def _concerns(rule, entity):
    """True when the rule measures this kind of element, in its language
    and with its visibility."""
    if rule.scope != entity.kind or rule.metric not in entity.metrics:
        return False
    if rule.languages and entity.language not in rule.languages:
        return False
    return rule.applies_to != "public" or entity.is_public


# uses-cert: stamp GOLD 573C-BA0C-587C-EE71
def _waived(rule, entity):
    """True for a signature rule on a function whose signature an
    external framework imposes (see signatures.py)."""
    return rule.signature_rule and entity.external_signature is not None


# uses-cert: stamp GOLD D168-C273-ED71-5FAF
def waived_rules(rules, entity):
    """Ids of the rules that concern the element but are waived for it."""
    return [rule.id for rule in rules
            if _concerns(rule, entity) and _waived(rule, entity)]


# uses-cert: stamp GOLD 13B6-B34D-3A7F-9C05
def _passes(rule, value):
    """True when the measured value meets the threshold."""
    return OPERATORS[rule.operator](value, rule.threshold)


# uses-cert: stamp GOLD A4D0-3A7E-C57D-7FCE
def _violation(rule, entity, suppressed):
    """Violation of the rule by the element."""
    return Violation(
        rule_id=rule.id, severity=rule.severity, title=rule.title,
        metric=rule.metric, value=entity.metrics[rule.metric],
        threshold=rule.threshold, operator=rule.operator,
        line=entity.start_line,
        suppressed=suppressions.is_suppressed(rule.id, suppressed),
    )
