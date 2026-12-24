# uses-cert: stamp-file GOLD C4FD-56F9-DBE8-C13A
"""Application of the rules to the analysed elements."""
from . import suppressions
from .comparison import passes
from .model import Violation
from .transition import NO_GRACE


# uses-cert: stamp GOLD 2BA0-5D7F-14B0-CB2E
def evaluate(module, rules, grace=NO_GRACE):
    """Compute the violations of every element of a source file; grace
    tells which of them fall in the grace period of their rule."""
    file_wide = module.suppressions
    for entity in module.walk():
        suppressed = entity.suppressions | file_wide
        entity.violations = [
            _violation(rule, entity, suppressed, grace)
            for rule in rules if _applies(rule, entity)
            and not _passes(rule, entity.metrics[rule.metric])
        ]


# uses-cert: stamp GOLD 525C-0827-F12B-2845
def _applies(rule, entity):
    """True when the rule concerns this element."""
    if not _measures(rule, entity):
        return False
    if rule.languages and entity.language not in rule.languages:
        return False
    return rule.applies_to != "public" or entity.is_public


# uses-cert: stamp GOLD FE56-97F7-6CCD-E5B5
def _measures(rule, entity):
    """True when the rule measures this kind of element. Signature rules
    do not measure a function whose signature is imposed from outside."""
    if rule.scope != entity.kind or rule.metric not in entity.metrics:
        return False
    return not (rule.signature_rule and entity.external_signature)


# uses-cert: stamp GOLD DEEB-D7C5-5DF5-572A
def _passes(rule, value):
    """True when the measured value meets the threshold."""
    return passes(rule.operator, value, rule.threshold)


# uses-cert: stamp GOLD EEE2-1D59-0700-2027
def _violation(rule, entity, suppressed, grace):
    """Violation of the rule by the element."""
    deadline = grace.deadline(rule, entity)
    return Violation(
        rule_id=rule.id, severity=rule.severity, title=rule.title,
        metric=rule.metric, value=entity.metrics[rule.metric],
        threshold=rule.threshold, operator=rule.operator,
        line=entity.start_line,
        suppressed=suppressions.is_suppressed(rule.id, suppressed),
        deprecated_until=deadline.isoformat() if deadline else "",
    )
