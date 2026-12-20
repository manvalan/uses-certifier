# uses-cert: stamp-file GOLD 413F-4EB6-7D52-837F
"""Swallowed errors of C++ functions, measured on the tree-sitter tree.

A swallowed error is one of three things in the body of a function:
- a catch clause whose block is empty (no statement and no comment);
- an ESP-IDF call that returns an error code, used as a statement, so
  that its result is thrown away;
- the same call cast to void, which discards the result on purpose.

Calls to ESP-IDF functions that return void are not errors. Macros such as
ESP_ERROR_CHECK are not calls of an error prefix, so they are not counted.
A qualified call such as std::esp_x() is not matched: only a plain name
counts. Lambdas and nested functions are not walked.
This module does not import tree_sitter.
"""
from ..constants import (
    CPP_ARGUMENT_FIELD,
    CPP_ASSIGNMENT_NODE,
    CPP_BODY_NODE,
    CPP_CALL_NODE,
    CPP_CAST_NODE,
    CPP_CAST_TYPE_FIELD,
    CPP_CAST_VALUE_FIELD,
    CPP_CATCH_NODE,
    CPP_CODE_CLOSE_MARKER,
    CPP_CODE_FENCE,
    CPP_CODE_LINE_ENDINGS,
    CPP_CODE_OPEN_MARKER,
    CPP_COMMENT_NODE,
    CPP_COMPARISON_OPERATORS,
    CPP_DOC_ABOVE_PREFIXES,
    CPP_ERROR_PREFIXES,
    CPP_EXPECTED_VOID_PREFIX,
    CPP_EXPRESSION_STATEMENT,
    CPP_FIELD_EXPRESSION,
    CPP_FIELD_IDENTIFIER_NODE,
    CPP_FIELD_NAME_FIELD,
    CPP_IDENTIFIER_NODE,
    CPP_LEFT_FIELD,
    CPP_MEMBER_DECLARATION_NODES,
    CPP_MUTABLE_TEXT,
    CPP_NON_CODE_PREFIXES,
    CPP_OPERATOR_PREFIX,
    CPP_RETURN_NODE,
    CPP_STATUS_SUFFIXES,
    CPP_STATUS_TYPES,
    CPP_THIS_DEREF_TEXT,
    CPP_THIS_NODE,
    CPP_TYPE_FIELD,
    CPP_TYPE_QUALIFIER_NODE,
    CPP_UPDATE_NODE,
    CPP_VOID_TEXT,
)
from . import cppclasses, cppmetrics, cppsyntax, espidf
from .cppmetrics import own_nodes


# uses-cert: stamp GOLD E599-C749-4B60-94FE
def swallowed_errors(function):
    """Number of swallowed errors in the body of a function definition node.

    Each empty catch clause, each discarded error call and each void cast
    of an error call counts once. Errors inside lambdas are not counted.
    """
    body = function.child_by_field_name("body")
    return sum(1 for node in own_nodes(body) if _is_swallowed(node))


# uses-cert: stamp GOLD 78BF-20CA-F79F-7D22
def _is_swallowed(node):
    """True for an empty catch clause or a statement that drops an error."""
    if node.type == CPP_CATCH_NODE:
        return _is_empty_catch(node)
    if node.type == CPP_EXPRESSION_STATEMENT:
        return _is_discarded_error(node)
    return False


# uses-cert: stamp GOLD 0C33-AD35-D9C5-8075
def _is_empty_catch(node):
    """True when the block of a catch clause has no statement inside its
    braces. A comment alone, such as "nothing to do", does not make the
    block non-empty."""
    body = node.child_by_field_name("body")
    return (body is not None and body.type == CPP_BODY_NODE
            and all(child.type == CPP_COMMENT_NODE
                    for child in body.named_children))


# uses-cert: stamp GOLD 3F9D-39F2-049C-7485
def _is_discarded_error(statement):
    """True when a statement is only an error call, or a void cast of one."""
    if statement.named_child_count != 1:
        return False
    expression = statement.named_children[0]
    if expression.type == CPP_CAST_NODE:
        expression = _void_cast_value(expression)
    return _is_error_call(expression)


# uses-cert: stamp GOLD 78BD-EE03-1AA4-7A61
def _void_cast_value(cast):
    """The value of a cast to void, or None when the cast is not to void."""
    type_node = cast.child_by_field_name(CPP_CAST_TYPE_FIELD)
    if type_node is None or type_node.text != CPP_VOID_TEXT:
        return None
    return cast.child_by_field_name(CPP_CAST_VALUE_FIELD)


# uses-cert: stamp GOLD 8EBB-1BAB-983F-C131
def _is_error_call(node):
    """True for a call of an ESP-IDF function that returns an error code."""
    if node is None or node.type != CPP_CALL_NODE:
        return False
    name = node.child_by_field_name("function")
    if name is None or name.type != CPP_IDENTIFIER_NODE:
        return False
    text = name.text.decode("utf-8")
    return (text.startswith(CPP_ERROR_PREFIXES)
            and text not in espidf.void_functions())


# uses-cert: stamp GOLD AA03-A966-3A5E-DC22
def mixes_command_and_query(function, fields):
    """True when a method changes one of its members and also returns a
    value a caller can use (AD-002).

    A constructor has no return type, so it does not mix. A const method
    may change only its mutable members. The fields are the data members
    of the class that holds the method, as bare names.
    """
    return _returns_value(function) and _changes_members(function, fields)


# uses-cert: stamp GOLD 1D37-25A2-68DB-1DE6
def _returns_value(function):
    """True when the function has a return type that carries a value: not
    void, not a status, and not an assignment operator returning *this."""
    type_node = function.child_by_field_name(CPP_TYPE_FIELD)
    if type_node is None or _is_status_type(type_node.text.decode("utf-8")):
        return False
    return not _is_self_returning_operator(function)


# uses-cert: stamp GOLD BF4B-6ED7-13F0-E29A
def _is_status_type(text):
    """True for void, the ESP-IDF status types, std::expected<void, ...>
    and the names that end in Error or Status."""
    return (text == CPP_VOID_TEXT.decode("utf-8")
            or text in CPP_STATUS_TYPES
            or text.startswith(CPP_EXPECTED_VOID_PREFIX)
            or text.endswith(CPP_STATUS_SUFFIXES))


# uses-cert: stamp GOLD D58B-5E2A-81D9-1754
def _is_self_returning_operator(function):
    """True for operator= and the compound assignment operators that
    return *this by reference."""
    name = cppmetrics.function_name(function).split("::")[-1]
    return (name.startswith(CPP_OPERATOR_PREFIX) and name.endswith("=")
            and name not in CPP_COMPARISON_OPERATORS
            and _returns_this(function))


# uses-cert: stamp GOLD 835A-85E4-B324-62F4
def _returns_this(function):
    """True when a return statement of the body returns *this."""
    body = function.child_by_field_name("body")
    return any(node.type == CPP_RETURN_NODE
               and any(child.text == CPP_THIS_DEREF_TEXT
                       for child in node.named_children)
               for node in own_nodes(body))


# uses-cert: stamp GOLD 0A62-4E9F-CE1E-6847
def _changes_members(function, fields):
    """True when the body writes a member. A const method may write only
    its mutable members."""
    written = _written_members(function, fields)
    if cppmetrics.is_const_method(function):
        written &= _mutable_members(function)
    return bool(written)


# uses-cert: stamp GOLD 3E1C-7B42-F8A6-267E
def _written_members(function, fields):
    """Names of the members that the body of a function writes: this->x,
    or a bare field that no parameter or local hides."""
    body = function.child_by_field_name("body")
    shared = frozenset(fields) - cppmetrics.local_names(function)
    names = (_member_name(target, shared)
             for target in _write_targets(body))
    return {name for name in names if name is not None}


# uses-cert: stamp GOLD 59D0-F236-18BD-D1B0
def _write_targets(body):
    """Target expressions of the assignments and increments of a body."""
    targets = []
    for node in own_nodes(body):
        if node.type == CPP_ASSIGNMENT_NODE:
            targets.append(node.child_by_field_name(CPP_LEFT_FIELD))
        elif node.type == CPP_UPDATE_NODE:
            targets.append(node.child_by_field_name(CPP_ARGUMENT_FIELD))
    return targets


# uses-cert: stamp GOLD 6AB4-7695-F98E-E892
def _member_name(target, shared):
    """Name of the member that a write target changes; None when the
    target is not a member."""
    if target is None:
        return None
    if target.type == CPP_IDENTIFIER_NODE:
        name = target.text.decode("utf-8")
        return name if name in shared else None
    if _is_this_field(target):
        return target.child_by_field_name(CPP_FIELD_NAME_FIELD).text.decode(
            "utf-8")
    return None


# uses-cert: stamp GOLD B01D-20A1-C21E-A4A7
def _is_this_field(node):
    """True for this->name."""
    if node.type != CPP_FIELD_EXPRESSION:
        return False
    argument = node.child_by_field_name(CPP_ARGUMENT_FIELD)
    return argument is not None and argument.type == CPP_THIS_NODE


# uses-cert: stamp GOLD 0860-E264-B973-F64C
def _mutable_members(function):
    """Names of the mutable data members of the class that holds the
    function; none when the function is not defined inside its class."""
    holder = cppclasses.enclosing_class(function)
    if holder is None:
        return frozenset()
    return frozenset(name
                     for declaration in cppsyntax.walk(holder)
                     if _is_mutable_declaration(declaration)
                     for name in _field_identifiers(declaration))


# uses-cert: stamp GOLD D597-02F4-F4C4-61E0
def _is_mutable_declaration(node):
    """True for a member declaration with the mutable specifier."""
    return (node.type in CPP_MEMBER_DECLARATION_NODES
            and any(child.type == CPP_TYPE_QUALIFIER_NODE
                    and child.text == CPP_MUTABLE_TEXT
                    for child in node.children))


# uses-cert: stamp GOLD 2B60-8CD8-3099-ABDA
def _field_identifiers(declaration):
    """Names of the field identifiers under a declaration."""
    return [node.text.decode("utf-8")
            for node in cppsyntax.walk(declaration)
            if node.type == CPP_FIELD_IDENTIFIER_NODE]


# uses-cert: stamp GOLD 05C3-3B76-C693-DB89
def commented_code_lines(root, source):
    """Number of comment lines that hold code (CC-012).

    A line counts when its text, without the comment markers, ends like a
    statement (; { or }) and parses as C++ without errors. Doxygen
    comments, the code examples between @code and @endcode or between
    code fences, and the closing namespace or end-of-block comments do not
    count. The source is the bytes the tree was parsed from.
    """
    lines = [line
             for node in cppsyntax.walk(root)
             if node.type == CPP_COMMENT_NODE
             for line in _comment_lines(cppsyntax.node_text(node, source))]
    return sum(1 for text in _outside_code_blocks(lines)
               if _is_code_text(text))


# uses-cert: stamp GOLD A3EB-4A80-CD8A-56B7
def _comment_lines(text):
    """The (content, candidate) pairs of a comment, one per line. A Doxygen
    comment is never a candidate, but its markers still count."""
    candidate = not text.startswith(CPP_DOC_ABOVE_PREFIXES)
    return [(content, candidate) for content in _contents(text)]


# uses-cert: stamp GOLD 60E0-E960-B502-EDF6
def _contents(text):
    """The text of each line of a comment, without its markers."""
    if text.startswith("//"):
        return [text[2:].strip()]
    inner = text[2:-2] if text.endswith("*/") else text[2:]
    return [line.strip().lstrip("*").strip()
            for line in inner.splitlines()]


# uses-cert: stamp GOLD 7286-6A9B-67B4-FAD8
def _outside_code_blocks(lines):
    """The candidate contents outside the @code and fenced blocks. Marker
    lines themselves are dropped."""
    kept, inside = [], False
    for content, candidate in lines:
        if _is_marker(content):
            inside = _after_marker(inside, content)
        elif candidate and not inside:
            kept.append(content)
    return kept


# uses-cert: stamp GOLD 23F2-07D4-0BA0-26CE
def _is_marker(content):
    """True for a line that opens or closes a code example."""
    return any(marker in content for marker in (
        CPP_CODE_OPEN_MARKER, CPP_CODE_CLOSE_MARKER, CPP_CODE_FENCE))


# uses-cert: stamp GOLD 4BE7-07BF-BA58-462E
def _after_marker(inside, content):
    """Whether a code example is open after a marker line; a fence toggles
    it, @code opens it and @endcode closes it."""
    if CPP_CODE_CLOSE_MARKER in content:
        return False
    if CPP_CODE_OPEN_MARKER in content:
        return True
    return not inside


# uses-cert: stamp GOLD 0214-B3DF-DC32-9C5A
def _is_code_text(text):
    """True for a comment text that ends like a statement and parses."""
    if (not text.endswith(CPP_CODE_LINE_ENDINGS)
            or text.startswith(CPP_NON_CODE_PREFIXES)):
        return False
    return not cppsyntax.parse(text).errors
