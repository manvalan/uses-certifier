# uses-cert: stamp-file GOLD 4C01-6F8C-885C-B601
"""Metrics of C++ functions, measured on the tree-sitter tree.

The nesting rules mirror uses_certifier.analyzers.pymetrics.max_nesting;
return_count and boolean_parameters mirror its return and bool counts.
This module does not import tree_sitter: it only walks the nodes that
cppsyntax provides.
"""
from ..constants import (
    CPP_BLOCK_NODES,
    CPP_BOOL_TEXT,
    CPP_CALL_NODE,
    CPP_CATCH_NODE,
    CPP_DECLARATION_NODE,
    CPP_FIELD_EXPRESSION,
    CPP_FUNCTION_DECLARATOR,
    CPP_FUNCTION_NODE,
    CPP_IDENTIFIER_NODE,
    CPP_IF_NODE,
    CPP_OPAQUE_NODES,
    CPP_LOOP_NODES,
    CPP_PARAMETER_NODES,
    CPP_PLAIN_DECLARATORS,
    CPP_RANGE_LOOP_NODE,
    CPP_REFERENCE_DECLARATOR,
    CPP_RETURN_NODE,
    CPP_STRUCTURED_BINDING_NODE,
    CPP_SWITCH_NODE,
    CPP_THIS_NODE,
    CPP_THIS_PREFIX,
    CPP_TRY_NODE,
    CPP_TYPE_QUALIFIER_NODE,
    CPP_CONST_TEXT,
)


# uses-cert: stamp GOLD 7861-6E2B-26EB-E33E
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


# uses-cert: stamp GOLD 4EBB-9C25-815A-8E74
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


# uses-cert: stamp GOLD B395-77C7-E59F-BA1F
def _depth_of(node, depth):
    """Deepest depth reached by a statement that sits at depth."""
    if node is None:
        return depth
    if node.type == CPP_IF_NODE:
        deepest = _if_depth(node, depth)
    elif node.type == CPP_TRY_NODE:
        deepest = _try_depth(node, depth)
    elif node.type in CPP_LOOP_NODES or node.type == CPP_SWITCH_NODE:
        deepest = _body_depth(node.child_by_field_name("body"), depth)
    elif node.type in CPP_BLOCK_NODES:
        deepest = _children_depth(node, depth)
    else:
        deepest = depth
    return deepest


# uses-cert: stamp GOLD F7E3-B25E-2854-3760
def _body_depth(body, depth):
    """Depth reached inside a nested body, one level deeper than depth."""
    if body is None:
        return depth
    return _depth_of(body, depth + 1)


# uses-cert: stamp GOLD 78EC-E1C2-D023-283F
def _children_depth(node, depth):
    """Deepest depth among the children of a block at the same depth."""
    return max((_depth_of(child, depth) for child in node.children),
               default=depth)


# uses-cert: stamp GOLD 086F-F1CA-2AD7-834A
def _if_depth(node, depth):
    """Deepest depth of an if statement with its optional else."""
    deepest = _body_depth(node.child_by_field_name("consequence"), depth)
    alternative = node.child_by_field_name("alternative")
    if alternative is None:
        return deepest
    return max(deepest, _else_depth(alternative, depth))


# uses-cert: stamp GOLD C255-CC98-6B73-1A57
def _else_depth(clause, depth):
    """Depth reached by an else clause: an else if stays at depth."""
    statement = clause.named_children[0]
    if statement.type == CPP_IF_NODE:
        return _if_depth(statement, depth)
    return _body_depth(statement, depth)


# uses-cert: stamp GOLD D9DA-A109-BA01-9421
def _try_depth(node, depth):
    """Deepest depth of a try statement and of its catch clauses."""
    bodies = [node.child_by_field_name("body")]
    bodies += [child.child_by_field_name("body")
               for child in node.children
               if child.type == CPP_CATCH_NODE]
    return max(_body_depth(body, depth) for body in bodies)


# uses-cert: stamp GOLD FFEF-FE41-B41B-D6B9
def return_count(function):
    """Number of return statements of a function definition node.

    Returns inside lambdas and nested functions belong to them and are not
    counted. co_return is a coroutine exit, not a return, and is not counted.
    """
    body = function.child_by_field_name("body")
    return sum(1 for node in own_nodes(body)
               if node.type == CPP_RETURN_NODE)


# uses-cert: stamp GOLD A1FD-ABF7-2E7E-38B3
def boolean_parameters(function):
    """Number of parameters of a function definition node of type bool.

    ``bool a``, ``const bool a`` and ``bool& a`` count. Pointers, arrays,
    other types such as std::vector<bool>, and non-bool parameters with a
    bool default (``int a = true``) do not count.
    """
    return sum(1 for node in _parameter_nodes(function) if _is_boolean(node))


# uses-cert: stamp GOLD F3B3-3BFD-5FAB-6C70
def own_nodes(root):
    """Nodes under root, depth first, without entering opaque nodes."""
    stack = [] if root is None else [root]
    while stack:
        node = stack.pop()
        yield node
        if node.type not in CPP_OPAQUE_NODES:
            stack.extend(node.children)


# uses-cert: stamp GOLD 434B-C77E-AF75-E7FE
def _parameter_nodes(function):
    """Parameter declarations of the parameter list of the function."""
    declarator = _function_declarator(function)
    if declarator is None:
        return []
    parameters = declarator.child_by_field_name("parameters")
    return [child for child in parameters.children
            if child.type in CPP_PARAMETER_NODES]


# uses-cert: stamp GOLD C808-8A56-AC16-BF51
def _function_declarator(function):
    """The function declarator, found through pointer or reference
    declarators that wrap it, or None when there is none."""
    node = function.child_by_field_name("declarator")
    while node is not None and node.type != CPP_FUNCTION_DECLARATOR:
        node = _wrapped_declarator(node)
    return node


# uses-cert: stamp GOLD 71F9-5B03-0206-14B5
def _is_boolean(parameter):
    """True for a parameter of plain type bool: not a pointer, an array or
    a function."""
    type_node = parameter.child_by_field_name("type")
    declarator = parameter.child_by_field_name("declarator")
    if type_node is None or type_node.text != CPP_BOOL_TEXT:
        return False
    return declarator is None or declarator.type in CPP_PLAIN_DECLARATORS


# uses-cert: stamp GOLD E019-FA4C-0238-343A
def activated_objects(function, fields=frozenset()):
    """Number of distinct names a function activates.

    Counts its parameters, every name declared in its body and the fields
    used as this->field. Calls to this->method() do not count, and neither
    do the names inside lambdas or nested functions, which are not walked.
    A bare name that is one of fields (the data members of its class) is
    the same field as this->name, unless a parameter or a local hides it.
    """
    body = function.child_by_field_name("body")
    local = _parameter_names(function) | _declared_names(body)
    names = (local | _field_names(body)
             | _bare_field_names(body, frozenset(fields) - local))
    return len(names)


# uses-cert: stamp GOLD BDFD-548A-02F1-B5AE
def _parameter_names(function):
    """Names declared by the parameters; an unnamed parameter adds none."""
    names = set()
    for parameter in _parameter_nodes(function):
        declarator = parameter.child_by_field_name("declarator")
        names.update(_declarator_names(declarator))
    return names


# uses-cert: stamp GOLD 7E11-FFB1-BB2B-4F03
def _declared_names(body):
    """Names declared by the declarations of a body, outside lambdas."""
    names = set()
    for node in own_nodes(body):
        names.update(_declaration_names(node))
    return names


# uses-cert: stamp GOLD 97D3-A36A-5244-DD72
def _declaration_names(node):
    """Names introduced by one declaration or range-for; none otherwise."""
    if node.type == CPP_DECLARATION_NODE:
        declarators = node.children_by_field_name("declarator")
        return [name for declarator in declarators
                for name in _declarator_names(declarator)]
    if node.type == CPP_RANGE_LOOP_NODE:
        return _declarator_names(node.child_by_field_name("declarator"))
    return []


# uses-cert: stamp GOLD 8337-548C-476E-B5B2
def _declarator_names(node):
    """Names declared by a declarator, through the wrappers around it."""
    if node is None:
        return []
    if node.type == CPP_IDENTIFIER_NODE:
        return [node.text.decode("utf-8")]
    if node.type == CPP_STRUCTURED_BINDING_NODE:
        return [child.text.decode("utf-8") for child in node.named_children
                if child.type == CPP_IDENTIFIER_NODE]
    return _declarator_names(_wrapped_declarator(node))


# uses-cert: stamp GOLD 7792-5D4F-8F34-BB6B
def _wrapped_declarator(node):
    """The declarator that a pointer, reference or function declarator
    wraps. A reference declarator has no field name for it."""
    if node.type == CPP_REFERENCE_DECLARATOR:
        return node.named_children[0] if node.named_child_count else None
    return node.child_by_field_name("declarator")


# uses-cert: stamp GOLD 334F-4835-B144-E5E0
def _field_names(body):
    """The this->field accesses of a body, each name once."""
    return {CPP_THIS_PREFIX
            + node.child_by_field_name("field").text.decode("utf-8")
            for node in own_nodes(body) if _is_this_field(node)}


# uses-cert: stamp GOLD 8D49-9C40-78AB-97D8
def _bare_field_names(body, fields):
    """this->name for each bare identifier of a body that names a field."""
    return {CPP_THIS_PREFIX + name for name in _bare_identifiers(body)
            if name in fields}


# uses-cert: stamp GOLD 1289-A0C3-F87D-648F
def _bare_identifiers(body):
    """Names of the plain identifiers of a body that are not callees.

    A field access such as x.name has a field identifier, not an
    identifier, so it is not listed.
    """
    return {node.text.decode("utf-8") for node in own_nodes(body)
            if node.type == CPP_IDENTIFIER_NODE and not _is_callee(node)}


# uses-cert: stamp GOLD 5E8C-3C35-38A2-5594
def _is_this_field(node):
    """True for a this->field access that is not the callee of a call."""
    if node.type != CPP_FIELD_EXPRESSION:
        return False
    argument = node.child_by_field_name("argument")
    if argument is None or argument.type != CPP_THIS_NODE:
        return False
    return not _is_callee(node)


# uses-cert: stamp GOLD 9D4B-B0B7-9718-2680
def _is_callee(node):
    """True when the node is the function part of a call expression."""
    parent = node.parent
    return (parent is not None and parent.type == CPP_CALL_NODE
            and parent.child_by_field_name("function") == node)


# uses-cert: stamp GOLD 88E6-37D1-5B41-84DA
def local_names(function):
    """Names of the parameters and of the declarations of a function body:
    the names that hide a global or a field of the same name."""
    body = function.child_by_field_name("body")
    return _parameter_names(function) | _declared_names(body)


# uses-cert: stamp GOLD D046-B657-1DFE-9C57
def is_const_method(function):
    """True when the function declarator ends with the const qualifier."""
    declarator = _function_declarator(function)
    return declarator is not None and any(
        child.type == CPP_TYPE_QUALIFIER_NODE
        and child.text == CPP_CONST_TEXT
        for child in declarator.children)


# uses-cert: stamp GOLD BE05-3DBE-268E-2F5E
def function_name(function):
    """Text of the name a function is declared with, such as operator=
    or C::next; an empty string when the declarator has no name."""
    declarator = _function_declarator(function)
    name = None if declarator is None else declarator.child_by_field_name(
        "declarator")
    return "" if name is None else name.text.decode("utf-8")
