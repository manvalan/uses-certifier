# uses-cert: stamp-file GOLD 15DC-5249-0078-F442
"""uses-cert: external-signature[...] markers.

A function that an external framework calls through a type of its own
(a callback stored in the framework's table, an override of a virtual
method of an external class) must have the signature the framework
decides. The marker names that type in brackets and the framework after
them; the evaluator then waives, for that function only, the rules
marked signature_rule. The marker is not a suppression: every other rule
still applies.
"""
import re
from dataclasses import dataclass

from . import markers
from .hashing import lines_digest

KIND = "external-signature"
DECLARATION = re.compile(
    r"uses-cert:\s*external-signature(?:\[(?P<type>[^\]]*)\])?"
    r"(?P<framework>.*)")
COMMENT_CLOSER = "*/"
EXAMPLE = ("// uses-cert: external-signature[esp_blockdev_ops_t::read] "
           "ESP-IDF 6.1")
FUNCTION = "function"


# uses-cert: stamp GOLD 7FB9-71D5-86B9-C569
class MarkerError(ValueError):
    """An external-signature marker that cannot be accepted."""


# uses-cert: stamp GOLD AA6D-88ED-23D3-1916
@dataclass(frozen=True)
class ExternalSignature:
    """The external type and the framework that impose a signature."""

    external_type: str
    framework: str


# uses-cert: stamp GOLD FD6C-275E-7F8A-DB59
def parse(line, number):
    """The signature a marker line declares.

    Raises MarkerError when the external type or the framework is
    missing: without both the marker would be a bare suppression.
    """
    match = DECLARATION.search(line)
    external_type = (match.group("type") or "").strip()
    framework = match.group("framework").strip()
    framework = framework.removesuffix(COMMENT_CLOSER).strip()
    if not external_type or not framework:
        raise MarkerError(
            f"line {number}: {KIND} needs the external type in brackets "
            f"and the framework after them, as in: {EXAMPLE}")
    return ExternalSignature(external_type, framework)


# uses-cert: stamp GOLD 70B2-E626-24BC-0F85
def attach(module, lines):
    """Give every function of a source the signature its marker declares.

    lines are the original lines of the source, stamps included; the
    element line numbers must already refer to them.
    """
    for entity in module.walk():
        if entity.kind == module.kind or entity.synthetic:
            continue
        declared = _declared(lines, entity)
        if declared:
            _bind(entity, declared)


# uses-cert: stamp GOLD FE6B-187D-C770-8A16
def _declared(lines, entity):
    """The signature declared for an element, or None.

    The marker sits in the comment block right above the element or on
    the lines from its decorators to its definition line.
    """
    start = markers.block_above(lines, entity.first_line)
    found = [parse(line, number)
             for number, line in enumerate(
                 lines[start:entity.start_line], start + 1)
             if markers.kind(line) == KIND]
    if len(found) > 1:
        raise MarkerError(f"line {entity.start_line}: more than one "
                          f"{KIND} marker for {entity.qualname}")
    return found[0] if found else None


# uses-cert: stamp GOLD 35EE-4FF2-0BE9-8D1B
def _bind(entity, declared):
    """Record the signature on a function; its fingerprint covers it, so
    that adding, changing or removing the marker changes the stamp."""
    if entity.kind != FUNCTION:
        raise MarkerError(f"line {entity.start_line}: {KIND} applies "
                          f"only to functions, not to {entity.kind} "
                          f"{entity.qualname}")
    entity.external_signature = declared
    entity.source_hash = lines_digest(
        [entity.source_hash, KIND, declared.external_type,
         declared.framework])
