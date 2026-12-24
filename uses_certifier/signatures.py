# uses-cert: stamp-file GOLD F4B9-D78E-01C0-AC40
"""Functions whose signature an external framework imposes.

A callback stored in a framework's table, or the override of a virtual
method of an external class, must keep the signature the framework
decided. It is declared by a comment on its definition line or in the
marker block above it, naming the external type and the framework, as
in `uses-cert: external-signature[esp_blockdev_ops_t::read] ESP-IDF 6.1`.
Such a function is exempt from the rules marked signature_rule, and
only from them. The certificate lists every declaration.
"""
import re
from dataclasses import dataclass

from . import markers

KIND = "external-signature"
DECLARATION = re.compile(
    r"uses-cert:\s*external-signature(?:\[(?P<imposed_by>[^\]]*)\])?"
    r"(?P<framework>.*)")
COMMENT_CLOSE = "*/"


# uses-cert: stamp GOLD 22A9-254C-B2CE-D893
class SignatureError(ValueError):
    """A malformed external-signature marker, or one on no function."""


# uses-cert: stamp GOLD 204B-F427-E78C-82F5
@dataclass(frozen=True)
class ExternalSignature:
    """Who imposes a function's signature: external type and framework."""

    imposed_by: str
    framework: str


# uses-cert: stamp GOLD FB9F-8348-A42D-5AA6
def parse(line):
    """The declaration of a marker line; malformed markers are refused."""
    match = DECLARATION.search(line)
    imposed_by = (match.group("imposed_by") or "").strip()
    framework = match.group("framework").replace(COMMENT_CLOSE, "")
    if not imposed_by or not framework.strip():
        raise SignatureError(
            "external-signature needs [<external type or method>] and "
            f"the framework: {line.strip()}")
    return ExternalSignature(imposed_by, framework.strip())


# uses-cert: stamp GOLD 4CDE-6C97-79BB-7A60
def attach(module, lines):
    """Give each declared function of a source its external signature.

    Lines are those of the analysed (stamp-free) source. A marker that
    declares no function makes the whole source fail.
    """
    pending = {number: line for number, line in enumerate(lines, 1)
               if markers.kind(line) == KIND}
    for entity in module.walk():
        if entity.kind == "function":
            _claim(entity, lines, pending)
    if pending:
        raise SignatureError(
            "external-signature is not on a function definition: "
            f"{pending[min(pending)].strip()}")


# uses-cert: stamp GOLD 3036-7754-BC55-BE86
def _claim(entity, lines, pending):
    """Take the markers from the block above a function to its
    definition line."""
    first = markers.block_above(lines, entity.first_line) + 1
    found = [pending.pop(number)
             for number in range(first, entity.start_line + 1)
             if number in pending]
    if len(found) > 1:
        raise SignatureError(
            f"more than one external-signature on {entity.qualname}")
    if found:
        entity.external_signature = parse(found[0])


# uses-cert: stamp GOLD AA06-C3E5-C8CE-17B4
def declared(entities):
    """Certificate entries of the elements with an external signature."""
    return [
        {"path": e.path, "function": e.qualname, "line": e.start_line,
         "imposed_by": e.external_signature.imposed_by,
         "framework": e.external_signature.framework}
        for e in entities if e.external_signature
    ]
