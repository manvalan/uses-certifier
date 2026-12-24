# uses-cert: stamp-file GOLD A67B-216A-4BFB-0354
"""Identity of C++ overloads by their signature (micro-step 0.10).

The signature of a function definition is its parameter types in
parentheses, followed by its const and ref-qualifiers: ``(int)``,
``(const char*)``, ``(int) const``. Parameter names, default values and
spaces do not take part in it, and a top-level const is moved to the
front, so ``const T&`` and ``T const&`` are the same type. The syntax
tree is read only; this module does not import tree_sitter.
"""
import re

from ..constants import (
    CPP_ANGLE_CLOSE,
    CPP_ANGLE_OPEN,
    CPP_CONST_TEXT,
    CPP_CONST_WORD,
    CPP_DECLARATOR_MARKERS,
    CPP_ELLIPSIS,
    CPP_PARAMETER_NODES,
    CPP_REF_QUALIFIER_NODE,
    CPP_TOKEN_PATTERN,
    CPP_TYPE_QUALIFIER_NODE,
    CPP_VOID_TYPE,
    CPP_WORD_PATTERN,
)
from . import cppmetrics

TOKEN = re.compile(CPP_TOKEN_PATTERN)
WORD = re.compile(CPP_WORD_PATTERN)


# uses-cert: stamp GOLD 07D0-346D-1673-09EF
def signature_of(function, source):
    """Signature of a function definition node, such as ``(int,char)``
    or ``(int) const``; None when the node has no function declarator.

    ``source`` is the bytes of the text the tree was parsed from.
    """
    declarator = cppmetrics._function_declarator(function)
    if declarator is None:
        return None
    parameters = declarator.child_by_field_name("parameters")
    types = _parameter_types(parameters, source)
    return "(" + ",".join(types) + ")" + _qualifiers(declarator)


# uses-cert: stamp GOLD 34E5-DC44-C493-8BF7
def name_overloads(pairs):
    """Append the signature to the qualname of every overload.

    ``pairs`` holds (entity, signature) tuples. Only the names that
    several entities share change; a unique name keeps its qualname.
    The base name of an entity is never changed.
    """
    groups = {}
    for entity, signature in pairs:
        groups.setdefault(entity.qualname, []).append((entity, signature))
    for members in groups.values():
        if len(members) > 1:
            for entity, signature in members:
                entity.qualname += signature or ""


# uses-cert: stamp GOLD 8039-50DA-472E-123C
def _parameter_types(parameters, source):
    """Normalised type of each parameter, in order; a lone void is none."""
    types = [_parameter_type(node, source) for node in parameters.children
             if _is_parameter(node)]
    if types == [CPP_VOID_TYPE]:
        return []
    return types


# uses-cert: stamp GOLD A76A-95C2-4292-0D7F
def _is_parameter(node):
    """True for a parameter declaration, optional or variadic."""
    return node.type in CPP_PARAMETER_NODES or node.type == CPP_ELLIPSIS


# uses-cert: stamp GOLD 3EB2-83B7-E348-483D
def _parameter_type(node, source):
    """Type of one parameter, with the markers of its declarator."""
    if node.type == CPP_ELLIPSIS:
        return CPP_ELLIPSIS
    end = _type_end(node)
    text = source[node.start_byte:end].decode("utf-8")
    return _normalised(text) + _markers(node)


# uses-cert: stamp GOLD AE93-2253-AEBE-D280
def _type_end(node):
    """Byte where the type of a parameter ends: its declarator starts it,
    or else its type node, or else the parameter itself."""
    declarator = node.child_by_field_name("declarator")
    if declarator is not None:
        return declarator.start_byte
    type_node = node.child_by_field_name("type")
    return node.end_byte if type_node is None else type_node.end_byte


# uses-cert: stamp GOLD C911-3633-E979-FCF7
def _markers(node):
    """The pointer, reference and array characters of a declarator; the
    names and the digits of the declarator are not part of the type."""
    declarator = node.child_by_field_name("declarator")
    if declarator is None:
        return ""
    text = declarator.text.decode("utf-8")
    return "".join(char for char in text
                   if char in CPP_DECLARATOR_MARKERS)


# uses-cert: stamp GOLD 7F2E-BDA4-D9E0-463E
def _normalised(text):
    """Tokens of a type text, its top-level const first, joined with a
    space only between two words."""
    return _join(_const_first(TOKEN.findall(text)))


# uses-cert: stamp GOLD 1C26-4451-58B2-8AE9
def _const_first(tokens):
    """The tokens with every const outside angle brackets moved first."""
    leading, rest, depth = [], [], 0
    for token in tokens:
        depth = _depth_after(token, depth)
        if token == CPP_CONST_WORD and depth == 0:
            leading.append(token)
        else:
            rest.append(token)
    return leading + rest


# uses-cert: stamp GOLD C014-A2AD-7D0C-BFBE
def _depth_after(token, depth):
    """Angle bracket depth once the token has been read."""
    if token == CPP_ANGLE_OPEN:
        return depth + 1
    if token == CPP_ANGLE_CLOSE:
        return depth - 1
    return depth


# uses-cert: stamp GOLD FF32-6FF1-4BC6-EF2B
def _join(tokens):
    """Tokens joined with a space only where two words meet."""
    text = ""
    for token in tokens:
        space = " " if _is_word(text[-1:]) and _is_word(token) else ""
        text += space + token
    return text


# uses-cert: stamp GOLD F8AB-00EB-1DC2-6828
def _is_word(text):
    """True when the text starts with a word character."""
    return WORD.match(text) is not None


# uses-cert: stamp GOLD 78A7-5770-F263-A2BE
def _qualifiers(declarator):
    """The const and ref-qualifiers after the parameter list."""
    return "".join(" " + child.text.decode("utf-8")
                   for child in declarator.children
                   if _is_qualifier(child))


# uses-cert: stamp GOLD 74F0-61FD-E51D-F049
def _is_qualifier(node):
    """True for a const qualifier or a ref-qualifier; noexcept is not."""
    if node.type == CPP_REF_QUALIFIER_NODE:
        return True
    return (node.type == CPP_TYPE_QUALIFIER_NODE
            and node.text == CPP_CONST_TEXT)
