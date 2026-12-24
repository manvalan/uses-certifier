# uses-cert: stamp-file GOLD C1F7-068A-6DE4-6D4C
"""Class elements of C++ modules, read on the syntax tree.

Each class or struct with a body becomes an Entity of kind "class" whose
children are the functions defined inline in its body. Every other function
stays a child of the module, and so does every function of a file with
syntax errors: its tree is not reliable, so no class is built from it.

Only C++ modules use this module; the other languages group their methods
by qualified name in generic.py.
"""
from .. import suppressions
from ..constants import CPP_SCOPE_SEPARATOR
from ..hashing import lines_digest
from ..model import Entity
from . import cppclasses, cppdocs, cppowners, cppreverse, cppsyntax


# uses-cert: stamp GOLD 4640-6D3C-B836-5CD1
def build_tree(module, functions, source):
    """Children of a C++ module: its class elements, each with the functions
    defined inside it, the class elements of the methods defined out of line
    under the classes of the paired header, and the functions outside every
    class, in source order."""
    syntax = cppsyntax.parse(source.text)
    if syntax.errors:
        return list(functions)
    classes = _class_elements(syntax.root, module, source.text)
    unowned, owned = cppowners.attach_methods(
        functions, cppowners.header_classes(source.path), module)
    unowned = _attach_functions(unowned, classes)
    _add_outofline_methods(classes, source.path)
    return sorted(unowned + classes + owned,
                  key=lambda entity: entity.first_line)


# uses-cert: stamp GOLD C1D4-30FE-0962-D969
def _add_outofline_methods(classes, path):
    """Under a header, fold in the methods that its sources define out of
    line; the other files keep their classes as they are."""
    if not cppdocs.is_header(path):
        return
    for cls in classes:
        methods = cppreverse.outofline_methods(cls.qualname, path)
        if methods:
            _fold_outofline(cls, methods)


# uses-cert: stamp GOLD CA4E-C3E5-ADC6-50C0
def _fold_outofline(cls, methods):
    """Add the complexity of out-of-line methods to a header class, and
    fingerprint the class with them, so that a change in a body reaches
    the class."""
    cls.metrics["weighted_complexity"] += sum(
        method.cyclomatic_complexity for method in methods)
    cls.source_hash = lines_digest(
        [cls.source_hash] + sorted(method.source_hash for method in methods))


# uses-cert: stamp GOLD F4A4-02C2-4993-0F0F
def _class_elements(root, module, text):
    """Class elements of every class or struct with a body under root."""
    lines = text.splitlines()
    infos = cppclasses.classes(root, text.encode("utf-8"))
    return [_class_entity(info, module, lines) for info in infos]


# uses-cert: stamp GOLD 85C2-5302-A3DB-66FD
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


# uses-cert: stamp GOLD 0011-565C-BFF5-E38A
def _innermost(func, classes):
    """The class with the smallest line span that holds the function."""
    holders = [cls for cls in classes if _holds(cls, func)]
    return min(holders, key=_span, default=None)


# uses-cert: stamp GOLD 69E9-B15C-8ACD-BB97
def _holds(cls, func):
    """True when the function starts and ends inside the class lines."""
    return cls.start_line <= func.start_line and func.end_line <= cls.end_line


# uses-cert: stamp GOLD 5618-1B8F-F993-A98F
def _span(cls):
    """Number of lines between the first and the last line of a class."""
    return cls.end_line - cls.start_line


# uses-cert: stamp GOLD 6D0E-3E94-ED55-2982
def _set_weighted_complexity(cls):
    """Sum of the cyclomatic complexity of the inline functions of a class."""
    cls.metrics["weighted_complexity"] = sum(
        child.metrics["cyclomatic_complexity"] for child in cls.children)


# uses-cert: stamp GOLD 47D6-2B73-69E0-9599
def _class_entity(info, module, lines):
    """Class element of one ClassInfo, measured on its declaration."""
    start = cppsyntax.declaration_start_row(info.node)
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
