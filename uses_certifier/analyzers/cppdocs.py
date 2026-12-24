# uses-cert: stamp-file GOLD D5D3-68DC-EFF4-C71D
"""Documentation and visibility of C++ declarations, read on the tree.

The functions walk the nodes that cppsyntax provides and read comment text
through cppsyntax.node_text. This module does not import tree_sitter.
"""
from pathlib import PurePath

from ..constants import (
    CPP_ACCESS_NODE,
    CPP_COMMENT_NODE,
    CPP_DOC_ABOVE_PREFIXES,
    CPP_DOC_AFTER_PREFIXES,
    CPP_DOC_TRAILING_PREFIXES,
    CPP_EMPTY_BLOCK_COMMENT,
    CPP_MEMBER_LIST_NODE,
    CPP_NAMESPACE_NODE,
    CPP_PUBLIC_TEXT,
    CPP_STATIC_TEXT,
    CPP_STORAGE_CLASS_NODE,
    CPP_STRUCT_NODE,
    CPP_TEMPLATE_NODE,
    HEADER_SUFFIXES,
)
from . import cppsyntax


# uses-cert: stamp GOLD 3CC7-E18E-8A67-34F0
def has_doc_before(node, source):
    """True when a Doxygen comment sits right above the node, or a ``///<``
    or ``//!<`` comment follows it on the same line.

    The source is the bytes the tree was parsed from. A template
    declaration is the node that a comment above a templated function
    documents, so the comment is looked for above the template keyword.
    """
    anchor = _documented_node(node)
    return (_has_doc_above(anchor, source)
            or _has_doc_trailing(anchor, source))


# uses-cert: stamp GOLD 7072-2D07-180E-5949
def _documented_node(node):
    """The enclosing template declaration, or the node itself."""
    parent = node.parent
    if parent is not None and parent.type == CPP_TEMPLATE_NODE:
        return parent
    return node


# uses-cert: stamp GOLD 7606-8191-8107-43E0
def _has_doc_above(node, source):
    """True when the comment on the row right above is a Doxygen comment."""
    comment = node.prev_sibling
    if not _is_comment(comment):
        return False
    # The comment must end on the row right above: no blank line between.
    if node.start_point.row - comment.end_point.row != 1:
        return False
    return _is_doc_above(cppsyntax.node_text(comment, source))


# uses-cert: stamp GOLD D77F-9599-4356-CA40
def _is_doc_above(text):
    """True for a Doxygen comment that documents the node below it."""
    return (text.startswith(CPP_DOC_ABOVE_PREFIXES)
            and not text.startswith(CPP_DOC_AFTER_PREFIXES)
            and text != CPP_EMPTY_BLOCK_COMMENT)


# uses-cert: stamp GOLD 56B3-4B35-7DE6-6961
def _has_doc_trailing(node, source):
    """True when a ``///<`` or ``//!<`` comment ends the node's line."""
    comment = node.next_sibling
    if not _is_comment(comment):
        return False
    if comment.start_point.row != node.end_point.row:
        return False
    text = cppsyntax.node_text(comment, source)
    return text.startswith(CPP_DOC_TRAILING_PREFIXES)


# uses-cert: stamp GOLD AE58-5B63-7D76-22F4
def _is_comment(node):
    """True when the node is a comment."""
    return node is not None and node.type == CPP_COMMENT_NODE


# uses-cert: stamp GOLD 8D19-D9FF-C0D9-0CDB
def is_public_declaration(node):
    """True when a function definition is visible outside its file.

    A member follows the access of its class. A free function is public
    unless it is static. Anything inside an anonymous namespace is not.
    """
    if _in_anonymous_namespace(node):
        return False
    if _is_member(node):
        return _is_public_member(node)
    return not _is_static(node)


# uses-cert: stamp GOLD 5B3A-D843-FF5F-E114
def _in_anonymous_namespace(node):
    """True when an enclosing namespace has no name."""
    ancestor = node.parent
    while ancestor is not None:
        if _is_anonymous_namespace(ancestor):
            return True
        ancestor = ancestor.parent
    return False


# uses-cert: stamp GOLD D5DB-E039-EDBF-01BC
def _is_anonymous_namespace(node):
    """True for a namespace definition without a name."""
    return (node.type == CPP_NAMESPACE_NODE
            and node.child_by_field_name("name") is None)


# uses-cert: stamp GOLD D7FA-F9CB-B5C9-37D7
def _is_member(node):
    """True when the function is declared inside a class or struct body."""
    parent = node.parent
    return parent is not None and parent.type == CPP_MEMBER_LIST_NODE


# uses-cert: stamp GOLD D8A3-0DDE-35DC-F544
def _is_public_member(node):
    """A member is public under a public access specifier. With none
    before it, a struct is public and a class is private."""
    access = _last_access_before(node)
    if access is None:
        return _is_struct_body(node.parent)
    return access.text == CPP_PUBLIC_TEXT


# uses-cert: stamp GOLD F411-1336-352E-8BCE
def _last_access_before(node):
    """The nearest access specifier before the member, or None."""
    sibling = node.prev_sibling
    while sibling is not None and sibling.type != CPP_ACCESS_NODE:
        sibling = sibling.prev_sibling
    return sibling


# uses-cert: stamp GOLD 7717-43CE-350E-231A
def _is_struct_body(member_list):
    """True when the member list belongs to a struct."""
    return member_list.parent is not None and (
        member_list.parent.type == CPP_STRUCT_NODE)


# uses-cert: stamp GOLD D96F-2284-8802-B655
def _is_static(node):
    """True when the function has the static storage class."""
    return any(child.type == CPP_STORAGE_CLASS_NODE
               and child.text == CPP_STATIC_TEXT
               for child in node.children)


# uses-cert: stamp GOLD 0A0D-DAC8-A404-2A61
def is_header(path):
    """True when the file name has the suffix of a C++ header."""
    return PurePath(path).suffix in HEADER_SUFFIXES
