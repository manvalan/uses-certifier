# uses-cert: stamp-file GOLD F144-F9FD-7883-3AFE
"""Global state of C++ sources, read on the tree-sitter tree.

mutable_globals lists the mutable variables of file, namespace and extern
scope. global_statements counts, in one function, the writes to them, the
calls of methods that may change them and the static locals that are not
const. A parameter or a local with the same name hides the global.

This module does not import tree_sitter: it only walks the nodes that
cppsyntax provides.
"""
from ..constants import (
    CPP_ACCESS_NODES,
    CPP_ARGUMENT_FIELD,
    CPP_ASSIGNMENT_NODE,
    CPP_CALL_NODE,
    CPP_CONST_SPECIFIER_TEXTS,
    CPP_CONSTEXPR_TEXT,
    CPP_DECLARATION_NODE,
    CPP_DECLARATOR_FIELD,
    CPP_FIELD_EXPRESSION,
    CPP_FIELD_NAME_FIELD,
    CPP_FUNCTION_DECLARATOR,
    CPP_FUNCTION_FIELD,
    CPP_GLOBAL_SCOPE_NODES,
    CPP_IDENTIFIER_NODE,
    CPP_LEFT_FIELD,
    CPP_POINTER_DECLARATOR,
    CPP_READONLY_METHODS,
    CPP_REFERENCE_DECLARATOR,
    CPP_STATIC_TEXT,
    CPP_STORAGE_CLASS_NODE,
    CPP_TYPE_QUALIFIER_NODE,
    CPP_UPDATE_NODE,
)
from . import cppmetrics


# uses-cert: stamp GOLD 2E09-6B83-DA9A-22DA
def mutable_globals(root):
    """Sorted names of the mutable variables of file, namespace and extern
    scope, each name once. Functions, types and members of classes are not
    variables; a const variable, and a const reference, cannot change."""
    names = {name
             for declaration in _global_declarations(root)
             for name in _mutable_names(declaration)}
    return sorted(names)


# uses-cert: stamp GOLD 9900-2B09-AE5C-A0BE
def global_statements(function, global_names):
    """Writes to the global names, calls that may write one, and static
    locals that are not const, in the body of a function. Reads do not
    count. A name that a parameter or a local declares is not a global."""
    body = function.child_by_field_name("body")
    shared = frozenset(global_names) - cppmetrics.local_names(function)
    return sum(1 for node in cppmetrics.own_nodes(body)
               if _is_global_statement(node, shared))


# uses-cert: stamp GOLD D797-C89D-9463-F21D
def _global_declarations(root):
    """The declarations of file, namespace and extern scope. Blocks of
    namespaces and extern "C", and preprocessor branches, are entered;
    functions, classes and templates are not."""
    found = []
    pending = [root]
    while pending:
        node = pending.pop()
        if node.type == CPP_DECLARATION_NODE:
            found.append(node)
        elif node.type in CPP_GLOBAL_SCOPE_NODES:
            pending.extend(node.named_children)
    return found


# uses-cert: stamp GOLD 41A3-65F2-24AC-5D5F
def _mutable_names(declaration):
    """Names of the mutable variables that one declaration introduces."""
    names = []
    for declarator in declaration.children_by_field_name(
            CPP_DECLARATOR_FIELD):
        name = _variable_name(declarator)
        if name is not None and not _is_read_only(declaration, declarator):
            names.append(name)
    return names


# uses-cert: stamp GOLD 8500-1941-5BFA-E26A
def _variable_name(declarator):
    """Name of the variable a declarator declares; None for a function."""
    node = declarator
    while node is not None and node.type != CPP_IDENTIFIER_NODE:
        if node.type == CPP_FUNCTION_DECLARATOR:
            return None
        node = _inner_declarator(node)
    return None if node is None else node.text.decode("utf-8")


# uses-cert: stamp GOLD 3EE2-DA00-29CB-1203
def _inner_declarator(node):
    """The declarator that a pointer, reference, array or init declarator
    wraps; None when there is none."""
    if node.type == CPP_REFERENCE_DECLARATOR:
        return node.named_children[0] if node.named_child_count else None
    return node.child_by_field_name(CPP_DECLARATOR_FIELD)


# uses-cert: stamp GOLD 7B1E-1306-174D-D3C5
def _is_read_only(declaration, declarator):
    """True when the variable cannot change. A constexpr declaration is
    read-only; a pointer is read-only when its own const (``T* const p``)
    says so, whatever the pointee is; otherwise the const of the
    declaration decides, so that ``const T* p`` is mutable."""
    if _is_constexpr(declaration):
        return True
    pointer = _outer_pointer(declarator)
    if pointer is not None:
        return _is_const_qualified(pointer)
    return _has_const_specifier(declaration)


# uses-cert: stamp GOLD 8D35-E419-73A2-170E
def _is_constexpr(declaration):
    """True when the declaration carries the constexpr specifier."""
    return any(child.type == CPP_TYPE_QUALIFIER_NODE
               and child.text == CPP_CONSTEXPR_TEXT
               for child in declaration.children)


# uses-cert: stamp GOLD 4236-91C9-51AE-7BBB
def _outer_pointer(declarator):
    """The pointer declarator closest to the variable name, or None."""
    node = declarator
    while node is not None and node.type != CPP_IDENTIFIER_NODE:
        if node.type == CPP_POINTER_DECLARATOR:
            return node
        node = _inner_declarator(node)
    return None


# uses-cert: stamp GOLD CCF0-6E6A-166F-0782
def _has_const_specifier(declaration):
    """True when the declaration is const or constexpr."""
    return _is_const_qualified(declaration)


# uses-cert: stamp GOLD BF85-945A-6470-EFF3
def _is_const_qualified(node):
    """True when a child of the node is a const or constexpr qualifier."""
    return any(child.type == CPP_TYPE_QUALIFIER_NODE
               and child.text in CPP_CONST_SPECIFIER_TEXTS
               for child in node.children)


# uses-cert: stamp GOLD 07ED-9C14-3926-FA85
def _is_global_statement(node, names):
    """True for a write to a global, a call that may write one, or a
    static local that is not const."""
    return (_writes_global(node, names)
            or _calls_mutating_method(node, names)
            or _is_static_local(node))


# uses-cert: stamp GOLD 78FE-74C2-AEF5-1990
def _writes_global(node, names):
    """True for an assignment or an increment whose target is a global."""
    if node.type == CPP_ASSIGNMENT_NODE:
        target = node.child_by_field_name(CPP_LEFT_FIELD)
    elif node.type == CPP_UPDATE_NODE:
        target = node.child_by_field_name(CPP_ARGUMENT_FIELD)
    else:
        return False
    return _root_name(target) in names


# uses-cert: stamp GOLD 75C5-A36A-AA5B-34CF
def _root_name(node):
    """Name of the variable an access expression starts from, or None.
    The names of g, g.x, g[i] and *g all start from g."""
    while node is not None and node.type in CPP_ACCESS_NODES:
        node = node.child_by_field_name(CPP_ARGUMENT_FIELD)
    if node is None or node.type != CPP_IDENTIFIER_NODE:
        return None
    return node.text.decode("utf-8")


# uses-cert: stamp GOLD BFB9-B02E-7D5F-3C00
def _calls_mutating_method(node, names):
    """True for a call of a method, other than a read-only one, on a
    global object."""
    if node.type != CPP_CALL_NODE:
        return False
    callee = node.child_by_field_name(CPP_FUNCTION_FIELD)
    if callee is None or callee.type != CPP_FIELD_EXPRESSION:
        return False
    method = callee.child_by_field_name(CPP_FIELD_NAME_FIELD).text.decode(
        "utf-8")
    return (_root_name(callee.child_by_field_name(CPP_ARGUMENT_FIELD))
            in names and method not in CPP_READONLY_METHODS)


# uses-cert: stamp GOLD 367E-448F-4F04-DC74
def _is_static_local(node):
    """True for a static declaration that is not const or constexpr."""
    return (node.type == CPP_DECLARATION_NODE
            and _has_static_storage(node)
            and not _has_const_specifier(node))


# uses-cert: stamp GOLD 1582-B1DA-702C-EA47
def _has_static_storage(declaration):
    """True when the declaration has the static storage class."""
    return any(child.type == CPP_STORAGE_CLASS_NODE
               and child.text == CPP_STATIC_TEXT
               for child in declaration.children)
