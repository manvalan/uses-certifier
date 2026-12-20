# uses-cert: stamp-file GOLD C79C-F8A1-2CDC-565B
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
    CPP_BODY_NODE,
    CPP_CALL_NODE,
    CPP_CAST_NODE,
    CPP_CAST_TYPE_FIELD,
    CPP_CAST_VALUE_FIELD,
    CPP_CATCH_NODE,
    CPP_COMMENT_NODE,
    CPP_ERROR_PREFIXES,
    CPP_EXPRESSION_STATEMENT,
    CPP_IDENTIFIER_NODE,
    CPP_VOID_ERROR_PREFIX_FUNCTIONS,
    CPP_VOID_TEXT,
)
from .cppmetrics import _own_nodes


# uses-cert: stamp GOLD 6790-C2A2-DCB6-5A67
def swallowed_errors(function):
    """Number of swallowed errors in the body of a function definition node.

    Each empty catch clause, each discarded error call and each void cast
    of an error call counts once. Errors inside lambdas are not counted.
    """
    body = function.child_by_field_name("body")
    return sum(1 for node in _own_nodes(body) if _is_swallowed(node))


# uses-cert: stamp GOLD F2B6-0CB2-E842-3258
def _is_swallowed(node):
    """True for an empty catch clause or a statement that drops an error."""
    if node.type == CPP_CATCH_NODE:
        return _is_empty_catch(node)
    if node.type == CPP_EXPRESSION_STATEMENT:
        return _is_discarded_error(node)
    return False


# uses-cert: stamp GOLD 03D0-9E16-7E00-57AB
def _is_empty_catch(node):
    """True when the block of a catch clause has no statement inside its
    braces. A comment alone, such as "nothing to do", does not make the
    block non-empty."""
    body = node.child_by_field_name("body")
    return (body is not None and body.type == CPP_BODY_NODE
            and all(child.type == CPP_COMMENT_NODE
                    for child in body.named_children))


# uses-cert: stamp GOLD FB96-92A0-988D-4F8E
def _is_discarded_error(statement):
    """True when a statement is only an error call, or a void cast of one."""
    if statement.named_child_count != 1:
        return False
    expression = statement.named_children[0]
    if expression.type == CPP_CAST_NODE:
        expression = _void_cast_value(expression)
    return _is_error_call(expression)


# uses-cert: stamp GOLD 93A6-177E-47A7-0FE9
def _void_cast_value(cast):
    """The value of a cast to void, or None when the cast is not to void."""
    type_node = cast.child_by_field_name(CPP_CAST_TYPE_FIELD)
    if type_node is None or type_node.text != CPP_VOID_TEXT:
        return None
    return cast.child_by_field_name(CPP_CAST_VALUE_FIELD)


# uses-cert: stamp GOLD 65B8-2BFC-0EE0-6FD9
def _is_error_call(node):
    """True for a call of an ESP-IDF function that returns an error code."""
    if node is None or node.type != CPP_CALL_NODE:
        return False
    name = node.child_by_field_name("function")
    if name is None or name.type != CPP_IDENTIFIER_NODE:
        return False
    text = name.text.decode("utf-8")
    return (text.startswith(CPP_ERROR_PREFIXES)
            and text not in CPP_VOID_ERROR_PREFIX_FUNCTIONS)
