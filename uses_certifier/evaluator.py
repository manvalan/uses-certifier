# uses-cert: stamp-file GOLD 91A5-E9DD-5354-C986
"""Application of the rules to the analysed elements."""
import operator

from . import suppressions
from .model import Violation

OPERATORS = {
    "<=": operator.le, "<": operator.lt, ">=": operator.ge,
    ">": operator.gt, "==": operator.eq, "!=": operator.ne,
}


# uses-cert: stamp GOLD 5521-1BCF-852C-61FB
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


# uses-cert: stamp GOLD 2F30-17FD-DB60-5D42
def _applies(rule, entity):
    """True when the rule concerns this element."""
    if not _measures(rule, entity):
        return False
    if rule.languages and entity.language not in rule.languages:
        return False
    return rule.applies_to != "public" or entity.is_public


# uses-cert: stamp GOLD CD7C-A8A5-A8D6-A03D
def _measures(rule, entity):
    """True when the rule measures this kind of element. Signature rules
    do not measure a function whose signature is imposed from outside."""
    if rule.scope != entity.kind or rule.metric not in entity.metrics:
        return False
    return not (rule.signature_rule and entity.external_signature)


# uses-cert: stamp GOLD 3F0E-6DE9-93E7-07AC
def _passes(rule, value):
    """True when the measured value meets the threshold."""
    return OPERATORS[rule.operator](value, rule.threshold)


# uses-cert: stamp GOLD D5EB-CB38-8B48-08FF
def _violation(rule, entity, suppressed):
    """Violation of the rule by the element."""
    return Violation(
        rule_id=rule.id, severity=rule.severity, title=rule.title,
        metric=rule.metric, value=entity.metrics[rule.metric],
        threshold=rule.threshold, operator=rule.operator,
        line=entity.start_line,
        suppressed=suppressions.is_suppressed(rule.id, suppressed),
    )
