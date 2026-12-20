# uses-cert: stamp-file GOLD 82B8-A410-6640-7197
"""Class elements of C++ modules, read on the syntax tree.

Each class or struct with a body becomes an Entity of kind "class" whose
children are the functions defined inline in its body. Every other function
stays a child of the module, and so does every function of a file with
syntax errors: its tree is not reliable, so no class is built from it.

Only C++ modules use this module; the other languages group their methods
by qualified name in generic.py.
"""
from .. import suppressions
from ..constants import CPP_SCOPE_SEPARATOR, CPP_TEMPLATE_NODE
from ..hashing import lines_digest
from ..model import Entity
from . import cppclasses, cppsyntax


# uses-cert: stamp GOLD D3F4-9F0E-8B29-7D7D
def build_tree(module, functions, text):
    """Children of a C++ module: its class elements, each with the functions
    defined inside it, and the functions outside every class, in source
    order."""
    syntax = cppsyntax.parse(text)
    if syntax.errors:
        return list(functions)
    classes = _class_elements(syntax.root, module, text)
    free = _attach_functions(functions, classes)
    return sorted(free + classes, key=lambda entity: entity.first_line)


# uses-cert: stamp GOLD A340-7BBC-3749-7641
def _class_elements(root, module, text):
    """Class elements of every class or struct with a body under root."""
    lines = text.splitlines()
    infos = cppclasses.classes(root, text.encode("utf-8"))
    return [_class_entity(info, module, lines) for info in infos]


# uses-cert: stamp GOLD 49C8-E49E-CA6B-9BC3
def _attach_functions(functions, classes):
    """Give each function to the innermost class that holds it; return the
    functions that no class holds."""
    free = []
    for func in functions:
        owner = _innermost(func, classes)
        if owner is None:
            free.append(func)
        else:
            owner.children.append(func)
    for cls in classes:
        _set_weighted_complexity(cls)
    return free


# uses-cert: stamp GOLD 7222-DA33-4A7F-3F5B
def _innermost(func, classes):
    """The class with the smallest line span that holds the function."""
    holders = [cls for cls in classes if _holds(cls, func)]
    return min(holders, key=_span, default=None)


# uses-cert: stamp GOLD AA78-15C6-6A5A-378C
def _holds(cls, func):
    """True when the function starts and ends inside the class lines."""
    return cls.start_line <= func.start_line and func.end_line <= cls.end_line


# uses-cert: stamp GOLD BF47-2FC7-1077-84F6
def _span(cls):
    """Number of lines between the first and the last line of a class."""
    return cls.end_line - cls.start_line


# uses-cert: stamp GOLD 4B01-86C0-F3B2-7557
def _set_weighted_complexity(cls):
    """Sum of the cyclomatic complexity of the inline functions of a class."""
    cls.metrics["weighted_complexity"] = sum(
        child.metrics["cyclomatic_complexity"] for child in cls.children)


# uses-cert: stamp GOLD EC63-28DB-54EB-97C8
def _class_entity(info, module, lines):
    """Class element of one ClassInfo, measured on its declaration."""
    start = _start_row(info.node)
    end = info.node.end_point.row + 1
    span = lines[start - 1:end]
    return Entity(
        kind="class", name=info.qualname.split(CPP_SCOPE_SEPARATOR)[-1],
        qualname=info.qualname, language=module.language, path=module.path,
        first_line=start, start_line=start, end_line=end,
        source_hash=lines_digest(span),
        suppressions=suppressions.for_definition(lines, start, start),
        metrics={
            "field_count": info.field_count,
            "method_count": info.declared_method_count,
            "length_lines": end - start + 1,
            "has_docstring": info.has_docstring,
            "is_public": info.is_public,
            "undocumented_public_members": info.undocumented_public_members,
        },
    )


# uses-cert: stamp GOLD BFA8-FC05-9634-2813
def _start_row(node):
    """Row where a class starts: the template declaring it, when there is
    one, otherwise the class itself."""
    while node.parent is not None and node.parent.type == CPP_TEMPLATE_NODE:
        node = node.parent
    return node.start_point.row + 1
