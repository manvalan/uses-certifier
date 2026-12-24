# uses-cert: stamp-file GOLD 2B09-ECAA-FC97-6E6D
"""Design metrics of C and C++ functions, measured on the tree-sitter
tree (see designmetrics.py for Python).

- nondeterministic_queries: calls to a clock or a random source, and
  std::random_device variables, in a function whose return type carries
  a value (book 13.1.3). A function whose body is one return statement
  is an adapter, the seam that lets callers receive the value, and is
  not counted.
- boolean_validator: a function named as a validator whose return type
  is bool (book 7.2.4, Parse, don't validate).

Feature envy and Arrange Act Assert are measured for Python only.
This module does not import tree_sitter.
"""
import re

from ..constants import (
    BOOL_TYPE,
    CPP_CALL_NODE,
    CPP_NONDETERMINISTIC_CALL,
    CPP_RANDOM_DEVICE,
    CPP_RETURN_NODE,
    CPP_TYPE_FIELD,
)
from .cppapi import returns_value
from .cppmetrics import function_name, own_nodes
from .designmetrics import names_a_check

NONDETERMINISTIC = re.compile(CPP_NONDETERMINISTIC_CALL)
DECLARATION_NODE = "declaration"


# uses-cert: stamp GOLD 80E5-F2F5-EFB6-DF15
def design_metrics(function):
    """Design metrics of one function definition node."""
    return {
        "nondeterministic_queries": nondeterministic_queries(function),
        "boolean_validator": is_boolean_validator(function),
    }


# uses-cert: stamp GOLD 3071-34FE-0837-E491
def nondeterministic_queries(function):
    """Non-deterministic reads of a function that returns a value."""
    body = function.child_by_field_name("body")
    if not returns_value(function) or _is_adapter(body):
        return 0
    return sum(1 for node in own_nodes(body) if _is_nondeterministic(node))


# uses-cert: stamp GOLD F0AE-23B9-E107-6F5A
def _is_adapter(body):
    """True when the body holds a single return statement."""
    statements = [] if body is None else body.named_children
    return len(statements) == 1 and statements[0].type == CPP_RETURN_NODE


# uses-cert: stamp GOLD 5595-20A1-725A-488F
def _is_nondeterministic(node):
    """True for a call of a clock or random source, or a declaration of
    a std::random_device."""
    if node.type == CPP_CALL_NODE:
        callee = node.child_by_field_name("function")
        return callee is not None and bool(
            NONDETERMINISTIC.search(callee.text.decode("utf-8")))
    if node.type == DECLARATION_NODE:
        kind = node.child_by_field_name(CPP_TYPE_FIELD)
        return kind is not None and kind.text.decode(
            "utf-8").endswith(CPP_RANDOM_DEVICE)
    return False


# uses-cert: stamp GOLD E8F6-E6C1-2640-BE89
def is_boolean_validator(function):
    """True when a function named as a validator returns bool."""
    kind = function.child_by_field_name(CPP_TYPE_FIELD)
    if kind is None or kind.text.decode("utf-8") != BOOL_TYPE:
        return False
    return names_a_check(function_name(function).split("::")[-1])
