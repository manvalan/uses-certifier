# uses-cert: stamp-file GOLD 89A0-8CB0-998B-4156
"""Classes and structs of C++ source, read on the tree-sitter tree.

Each class or struct with a body becomes a ClassInfo: its scoped name,
its data members, its methods, the public members without documentation,
and whether the class itself is public and documented. Forward
declarations have no body and are not reported.

This module does not import tree_sitter: it only walks the nodes that
cppsyntax provides, and reuses the documentation and access rules of
cppdocs.
"""
from dataclasses import dataclass

from ..constants import (
    CPP_CLASS_BODY_FIELD,
    CPP_CLASS_NODE,
    CPP_DECLARATOR_FIELD,
    CPP_DECLARATOR_WRAPPERS,
    CPP_FUNCTION_DECLARATOR,
    CPP_FUNCTION_NODE,
    CPP_MEMBER_DECLARATION_NODES,
    CPP_NAME_FIELD,
    CPP_NAME_NODES,
    CPP_SCOPE_NODES,
    CPP_SCOPE_SEPARATOR,
    CPP_STATIC_TEXT,
    CPP_STORAGE_CLASS_NODE,
    CPP_STRUCT_NODE,
    CPP_TEMPLATE_NODE,
)
from . import cppdocs, cppsyntax


# uses-cert: stamp GOLD F207-EB8E-B6C0-A179
@dataclass(frozen=True)
class ClassInfo:
    """What the certifier measures of one class or struct definition.

    qualname joins the enclosing namespaces and classes with ``::``.
    field_count counts non-static data members; declared_method_count
    counts method declarations and definitions. undocumented_public_members
    counts the public members with no doc comment. is_public and
    has_docstring tell whether the class is visible and documented.
    """

    node: object
    qualname: str
    field_count: int
    declared_method_count: int
    undocumented_public_members: int
    is_public: bool
    has_docstring: bool


# uses-cert: stamp GOLD DC49-6B24-B1DE-54E7
def classes(root, source):
    """Every class or struct with a body under root, in source order.

    Nested classes are included. The source is the bytes the tree was
    parsed from, used to read the doc comments.
    """
    return [_class_info(node, source)
            for node in cppsyntax.walk(root) if _has_body(node)]


# uses-cert: stamp GOLD F4CF-7FC0-B857-9B01
def _has_body(node):
    """True for a class or struct specifier that defines a body."""
    return (node.type in (CPP_CLASS_NODE, CPP_STRUCT_NODE)
            and node.child_by_field_name(CPP_CLASS_BODY_FIELD) is not None)


# uses-cert: stamp GOLD EAAF-9958-FF17-9179
def _class_info(node, source):
    """The ClassInfo of one class or struct node."""
    members = _members(node.child_by_field_name(CPP_CLASS_BODY_FIELD))
    return ClassInfo(
        node=node,
        qualname=_qualname(node),
        field_count=sum(_field_count(inner) for _, inner in members),
        declared_method_count=sum(
            1 for _, inner in members if _is_method(inner)),
        undocumented_public_members=_undocumented(members, source),
        is_public=cppdocs.is_public_declaration(node),
        has_docstring=cppdocs.has_doc_before(_holder(node), source),
    )


# uses-cert: stamp GOLD 7F87-8468-1622-513E
def _members(body):
    """The (outer, inner) pairs of the members of a class body.

    The outer node is what sits in the body, a template declaration
    included; the inner node is the declaration it wraps.
    """
    pairs = [(node, _unwrap(node)) for node in body.named_children]
    return [(outer, inner) for outer, inner in pairs if _is_member(inner)]


# uses-cert: stamp GOLD EC83-1005-983E-3AB3
def _unwrap(node):
    """The declaration under a chain of template declarations."""
    while node.type == CPP_TEMPLATE_NODE:
        node = node.named_children[node.named_child_count - 1]
    return node


# uses-cert: stamp GOLD 566E-8DD0-8EDB-D59F
def _is_member(node):
    """True for a method definition, or a declaration of a method or of
    a data member."""
    if node.type == CPP_FUNCTION_NODE:
        return True
    if node.type not in CPP_MEMBER_DECLARATION_NODES:
        return False
    return _is_method(node) or _declarator_count(node) > 0


# uses-cert: stamp GOLD 32D7-63F2-70CE-1435
def _is_method(node):
    """True for a method definition or a function declaration."""
    if node.type == CPP_FUNCTION_NODE:
        return True
    return (node.type in CPP_MEMBER_DECLARATION_NODES
            and any(_wraps_function(child) for child in node.children))


# uses-cert: stamp GOLD 28C2-B042-F2A2-CFBB
def _wraps_function(node):
    """True when a declarator is a function, directly or through the
    pointer and reference declarators that wrap it."""
    if node.type == CPP_FUNCTION_DECLARATOR:
        return True
    if node.type not in CPP_DECLARATOR_WRAPPERS:
        return False
    return any(_wraps_function(child) for child in node.named_children)


# uses-cert: stamp GOLD 7A76-DD98-707E-0512
def _declarator_count(node):
    """Number of declarators of a declaration: ``int a, b;`` has two."""
    return len(node.children_by_field_name(CPP_DECLARATOR_FIELD))


# uses-cert: stamp GOLD E8A4-9D65-0F38-4F20
def _field_count(node):
    """Data members a member adds: none for a method or a static member."""
    if node.type not in CPP_MEMBER_DECLARATION_NODES:
        return 0
    if _is_method(node) or _is_static(node):
        return 0
    return _declarator_count(node)


# uses-cert: stamp GOLD AEC5-4EC7-D723-77C0
def _is_static(node):
    """True when the declaration has the static storage class."""
    return any(child.type == CPP_STORAGE_CLASS_NODE
               and child.text == CPP_STATIC_TEXT
               for child in node.children)


# uses-cert: stamp GOLD 35BE-59E0-0E8A-5D0D
def _undocumented(members, source):
    """Number of public members with no doc comment above or beside them."""
    return sum(1 for outer, inner in members
               if _is_undocumented_public(outer, inner, source))


# uses-cert: stamp GOLD B49C-EAB3-3057-BA44
def _is_undocumented_public(outer, inner, source):
    """True for a public member that has no doc comment."""
    return (cppdocs.is_public_declaration(outer)
            and not cppdocs.has_doc_before(inner, source))


# uses-cert: stamp GOLD D40E-B674-2C5D-CD91
def _holder(node):
    """The declaration that holds a class: a doc comment sits above it.

    A class declared inside a field or a declaration, such as
    ``struct S {} s;``, is documented above that declaration.
    """
    parent = node.parent
    if parent is not None and parent.type in CPP_MEMBER_DECLARATION_NODES:
        return parent
    return node


# uses-cert: stamp GOLD 2636-6CF5-ECD4-5524
def _qualname(node):
    """The scoped name of a class: enclosing scopes, then its own name."""
    names = []
    scope = node
    while scope is not None:
        name = _scope_name(scope)
        if name:
            names.append(name)
        scope = scope.parent
    return CPP_SCOPE_SEPARATOR.join(reversed(names))


# uses-cert: stamp GOLD 850F-8734-9C31-A6C4
def _scope_name(node):
    """The name of a namespace, class or struct; empty when it has none."""
    if node.type not in CPP_SCOPE_NODES:
        return ""
    name = node.child_by_field_name(CPP_NAME_FIELD)
    return "" if name is None else name.text.decode("utf-8")


# uses-cert: stamp GOLD 642E-E27E-E966-B17E
def field_names(node, source):
    """Names of the data members of a class node, the ones field_count
    counts. The source is the bytes the tree was parsed from."""
    members = _members(node.child_by_field_name(CPP_CLASS_BODY_FIELD))
    return frozenset(name for _, inner in members
                     for name in _member_names(inner, source))


# uses-cert: stamp GOLD 9BF5-952F-4685-1A09
def enclosing_class(node):
    """The innermost class or struct with a body that holds node, or None."""
    scope = node.parent
    while scope is not None and not _has_body(scope):
        scope = scope.parent
    return scope


# uses-cert: stamp GOLD 160F-6685-71D8-F5F5
def _member_names(node, source):
    """Names declared by a member; none for a method or a static member."""
    if _field_count(node) == 0:
        return []
    declarators = node.children_by_field_name(CPP_DECLARATOR_FIELD)
    return [_declarator_name(declarator, source)
            for declarator in declarators]


# uses-cert: stamp GOLD 3D5B-E3A8-10CF-BC72
def _declarator_name(node, source):
    """The name a declarator declares, through the declarators around it."""
    if node.type in CPP_NAME_NODES:
        return cppsyntax.node_text(node, source)
    inner = _wrapped_declarator(node)
    return "" if inner is None else _declarator_name(inner, source)


# uses-cert: stamp GOLD A8EE-8447-27B4-35C7
def _wrapped_declarator(node):
    """The declarator that a pointer, array or reference declarator wraps;
    None when there is none."""
    inner = node.child_by_field_name(CPP_DECLARATOR_FIELD)
    if inner is not None:
        return inner
    return node.named_children[0] if node.named_child_count else None
