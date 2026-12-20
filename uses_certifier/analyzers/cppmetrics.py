# uses-cert: stamp-file GOLD 3B64-16B4-14EB-1006
"""Nesting metric of C++ functions, measured on the tree-sitter tree.

The rules mirror uses_certifier.analyzers.pymetrics.max_nesting. This
module does not import tree_sitter: it only walks the nodes that
cppsyntax provides.
"""
from ..constants import (
    CPP_BLOCK_NODES,
    CPP_CATCH_NODE,
    CPP_FUNCTION_NODE,
    CPP_IF_NODE,
    CPP_LOOP_NODES,
    CPP_SWITCH_NODE,
    CPP_TRY_NODE,
)


# uses-cert: stamp GOLD EEE2-E2C4-3DB9-E09F
def function_nodes(root):
    """Every function definition under root, in source order.

    Functions in classes, namespaces and extern "C" blocks are included.
    The body of a function is not searched, so nested functions are not.
    """
    found = []
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type == CPP_FUNCTION_NODE:
            found.append(node)
        else:
            stack.extend(reversed(node.children))
    return found


# uses-cert: stamp GOLD 50CA-7200-77A5-543D
def max_nesting(function):
    """Deepest block nesting of a function definition node.

    The function body is depth 0. Python equivalents of each construct:
    - if, else if, else: the body of an if is one level deeper; an
      ``else if`` stays at the level of its if (Python elif); a plain
      else body is one level deeper (Python else);
    - for, range-for, while, do: the loop body is one level deeper
      (Python for, while);
    - with: no equivalent, C++ has no block that scopes a resource;
    - try, catch: the try body and each catch body are one level deeper
      (Python try, except); C++ has no finally;
    - switch: the switch body is one level deeper, and each case or
      default body inside it is at that same level (Python match, whose
      case bodies are one level deeper than the match);
    - nested functions, classes and lambdas: not traversed (Python
      NESTED_DEFS).
    """
    return _depth_of(function.child_by_field_name("body"), 0)


# uses-cert: stamp GOLD F8FD-F14A-7256-B866
def _depth_of(node, depth):
    """Deepest depth reached by a statement that sits at depth."""
    if node is None:
        return depth
    if node.type == CPP_IF_NODE:
        return _if_depth(node, depth)
    if node.type == CPP_TRY_NODE:
        return _try_depth(node, depth)
    if node.type in CPP_LOOP_NODES or node.type == CPP_SWITCH_NODE:
        return _body_depth(node.child_by_field_name("body"), depth)
    if node.type in CPP_BLOCK_NODES:
        return _children_depth(node, depth)
    return depth


# uses-cert: stamp GOLD D575-9296-397E-9A78
def _body_depth(body, depth):
    """Depth reached inside a nested body, one level deeper than depth."""
    if body is None:
        return depth
    return _depth_of(body, depth + 1)


# uses-cert: stamp GOLD B8F6-D4C7-B7CF-DED1
def _children_depth(node, depth):
    """Deepest depth among the children of a block at the same depth."""
    return max((_depth_of(child, depth) for child in node.children),
               default=depth)


# uses-cert: stamp GOLD CCBA-BECE-6087-62BA
def _if_depth(node, depth):
    """Deepest depth of an if statement with its optional else."""
    deepest = _body_depth(node.child_by_field_name("consequence"), depth)
    alternative = node.child_by_field_name("alternative")
    if alternative is None:
        return deepest
    return max(deepest, _else_depth(alternative, depth))


# uses-cert: stamp GOLD 3E5D-CBDC-CCDE-3AC8
def _else_depth(clause, depth):
    """Depth reached by an else clause: an else if stays at depth."""
    statement = clause.named_children[0]
    if statement.type == CPP_IF_NODE:
        return _if_depth(statement, depth)
    return _body_depth(statement, depth)


# uses-cert: stamp GOLD 8122-98F9-F122-49B2
def _try_depth(node, depth):
    """Deepest depth of a try statement and of its catch clauses."""
    bodies = [node.child_by_field_name("body")]
    bodies += [child.child_by_field_name("body")
               for child in node.children
               if child.type == CPP_CATCH_NODE]
    return max(_body_depth(body, depth) for body in bodies)
