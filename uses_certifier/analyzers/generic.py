# uses-cert: stamp-file GOLD AE02-FD03-CEF1-8EAE
"""Analysis of other languages through lizard."""
import re
from dataclasses import dataclass

from .. import suppressions
from ..constants import MIN_DUPLICATE_LINES
from ..hashing import lines_digest
from ..model import Entity
from . import (apimetrics, cppapi, cppclasses, cppdesign, cppdocs,
               cppglobals, cppidentity, cppmetrics, cppowners, cppstructure,
               cppsyntax, literals, lizardnames)
from .text import max_width, module_entity

SEPARATOR = re.compile(r"::|\.")


# uses-cert: stamp GOLD DE10-A1D9-BEA6-2AA4
@dataclass(frozen=True)
class _CppFile:
    """A C++ source measured for its functions: the bytes of its text, the
    real path that locates its header, and the classes of that header."""

    raw: bytes
    path: object
    declarations: dict
    global_names: list


# uses-cert: stamp GOLD BCB3-7F2C-A790-7F20
def supports(path):
    """True when lizard has a reader for the file extension."""
    return lizardnames.reader_for(path) is not None


# uses-cert: stamp GOLD F408-BB11-73A4-ADA9
def language_of(path):
    """Language name according to lizard (e.g. java, cpp, javascript)."""
    reader = lizardnames.reader_for(path)
    return reader.language_names[0] if reader else "unknown"


# uses-cert: stamp GOLD F774-1EDB-446F-529D
def analyze(path, text, relpath):
    """Analyse a non-Python source and return the module element."""
    module = module_entity(text, relpath, language_of(path))
    lines = text.splitlines()
    functions = [_function(f, lines, module)
                 for f in lizardnames.functions_of(path, text)]
    if module.language in literals.C_LIKE:
        _count_magic_numbers(module, functions, lines)
    if module.language == "cpp":
        _attach_cpp(module, functions, cppowners.CppSource(text, path))
        _name_cpp_overloads(module, text)
    else:
        module.children = _group_by_class(functions, module)
    return module


# uses-cert: stamp GOLD 426B-1AC5-6DED-4A25
def _attach_cpp(module, functions, source):
    """Class elements and measured functions of a C++ module."""
    module.children = cppstructure.build_tree(module, functions, source)
    _add_cpp_metrics(module, functions, source)


# uses-cert: stamp GOLD 9D61-B90A-262F-ECD0
def _name_cpp_overloads(module, text):
    """Name the C++ overloads by their parameter types.

    Runs after the tree and the metrics are built: the owners were found
    by the plain qualnames. A file with syntax errors keeps its names.
    """
    syntax = cppsyntax.parse(text)
    if syntax.errors:
        return
    nodes = cppmetrics.function_nodes(syntax.root)
    source = text.encode("utf-8")
    pairs = [(entity, _signature_for(entity, nodes, source))
             for entity in module.walk() if entity.kind == "function"]
    cppidentity.name_overloads(pairs)


# uses-cert: stamp GOLD 1F3C-47CD-C5A1-BBF6
def _signature_for(entity, nodes, source):
    """Signature of a function entity, or None when no node matches it."""
    node = _matching_node(nodes, entity)
    if node is None:
        return None
    return cppidentity.signature_of(node, source)


# uses-cert: stamp GOLD BA83-3668-7CAD-892F
def _add_cpp_metrics(module, functions, source):
    """Add max_nesting to the C++ functions, measured on the syntax tree.

    A file with syntax errors gets no nesting metric: its tree is not
    reliable, and the number of errors is reported instead.
    """
    syntax = cppsyntax.parse(source.text)
    if syntax.errors:
        module.metrics["parse_errors"] = len(syntax.errors)
        return
    cpp_file = _cpp_file(source, cppglobals.mutable_globals(syntax.root))
    module.metrics["mutable_globals"] = len(cpp_file.global_names)
    module.metrics["commented_code_lines"] = cppapi.commented_code_lines(
        syntax.root, cpp_file.raw)
    _measure_functions(functions, syntax.root, cpp_file)


# uses-cert: stamp GOLD 8F14-0400-11A4-057A
def _cpp_file(source, global_names):
    """The bytes, path, header classes and mutable globals of a C++ source."""
    return _CppFile(source.text.encode("utf-8"), source.path,
                    cppowners.header_classes(source.path), global_names)


# uses-cert: stamp GOLD 0BFC-CD25-065B-2C9B
def _measure_functions(functions, root, cpp_file):
    """Add the syntax metrics to each function that has a syntax node."""
    nodes = cppmetrics.function_nodes(root)
    for func in functions:
        node = _matching_node(nodes, func)
        if node is not None:
            fields = _fields_of(node, func.qualname, cpp_file)
            func.metrics.update(_node_metrics(node, cpp_file, fields))
            func.metrics.update(cppdesign.design_metrics(node))


# uses-cert: stamp GOLD B986-2E8B-DA71-963E
def _node_metrics(node, cpp_file, fields):
    """Metrics of one C++ function measured on its syntax node.

    is_public counts only for a definition in a header: a definition in a
    source file is never a public declaration.
    """
    return {
        "max_nesting": cppmetrics.max_nesting(node),
        "return_count": cppmetrics.return_count(node),
        "swallowed_errors": cppapi.swallowed_errors(node),
        "boolean_parameters": cppmetrics.boolean_parameters(node),
        "activated_objects": cppmetrics.activated_objects(node, fields),
        "global_statements": cppglobals.global_statements(
            node, cpp_file.global_names),
        "mixes_command_and_query": cppapi.mixes_command_and_query(
            node, fields),
        "has_docstring": cppdocs.has_doc_before(node, cpp_file.raw),
        "is_public": (cppdocs.is_header(cpp_file.path)
                      and cppdocs.is_public_declaration(node)),
    }


# uses-cert: stamp GOLD 61EA-60CA-BD58-85CA
def _fields_of(node, qualname, cpp_file):
    """Data members a C++ function can use: those of the class that holds
    it, or for an out-of-line definition those of its owner in the header."""
    holder = cppclasses.enclosing_class(node)
    if holder is not None:
        return cppclasses.field_names(holder, cpp_file.raw)
    return cppowners.owner_fields(cpp_file.declarations, qualname)


# uses-cert: stamp GOLD E10B-3A75-690D-1802
def _matching_node(nodes, func):
    """The syntax node of a lizard function, or None when not found.

    The node must start on or before the first line of the function and
    end on its last line. Of several candidates, the innermost one (the
    one starting last) is taken.
    """
    candidates = [
        node for node in nodes
        if node.start_point.row + 1 <= func.start_line
        and node.end_point.row + 1 == func.end_line
    ]
    return max(candidates, key=lambda node: node.start_point.row,
               default=None)


# uses-cert: stamp GOLD 5E11-9B20-84A9-E0B9
def _function(info, lines, module):
    """Function element from lizard's information."""
    span = lines[info.start_line - 1:info.end_line]
    entity = Entity(
        kind="function", name=SEPARATOR.split(info.name)[-1],
        qualname=info.name, language=module.language, path=module.path,
        first_line=info.start_line, start_line=info.start_line,
        end_line=info.end_line, source_hash=lines_digest(span),
        suppressions=suppressions.for_definition(
            lines, info.start_line, info.start_line),
        metrics={
            "cyclomatic_complexity": info.cyclomatic_complexity,
            "parameter_count": info.parameter_count,
            "length_lines": info.end_line - info.start_line + 1,
            "max_line_width": max_width(span),
        },
    )
    entity.metrics.update(apimetrics.text_metrics(entity.name, span))
    entity.body_hash = _body_hash(span)
    return entity


# uses-cert: stamp GOLD 9FA6-F7E5-8E1E-E2D8
def _count_magic_numbers(module, functions, lines):
    """Magic numbers of every function and of the rest of the file."""
    for func in functions:
        span = lines[func.start_line - 1:func.end_line]
        func.metrics["magic_numbers"] = literals.c_like_function(span)
    module.metrics["magic_numbers"] = literals.c_like_module(
        lines, [(f.start_line, f.end_line) for f in functions])


# uses-cert: stamp GOLD 44E9-D246-DFBD-735D
def _body_hash(span):
    """Fingerprint of a body on its non-blank lines without indentation,
    or "" when it is too short to count as duplication."""
    lines = [line.strip() for line in span[1:] if line.strip()]
    if len(span) < MIN_DUPLICATE_LINES:
        return ""
    return lines_digest(lines)


# uses-cert: stamp GOLD 2212-15A4-F8E4-DD9B
def _group_by_class(functions, module):
    """Group methods under classes derived from their qualified names."""
    classes, top = {}, []
    for func in functions:
        owner = func.qualname[:-len(func.name)].rstrip(":.")
        if not owner:
            top.append(func)
            continue
        classes.setdefault(owner, []).append(func)
    return top + [_class(name, methods, module)
                  for name, methods in classes.items()]


# uses-cert: stamp GOLD C2C8-056B-D64D-5A54
def _class(qualname, methods, module):
    """Synthetic class element rebuilt from its methods."""
    start = min(m.start_line for m in methods)
    end = max(m.end_line for m in methods)
    return Entity(
        kind="class", name=SEPARATOR.split(qualname)[-1], qualname=qualname,
        language=module.language, path=module.path, first_line=start,
        start_line=start, end_line=end, synthetic=True,
        source_hash=lines_digest(m.source_hash for m in methods),
        children=methods,
        metrics={
            "method_count": len(methods),
            "weighted_complexity": sum(
                m.metrics["cyclomatic_complexity"] for m in methods),
            "length_lines": end - start + 1,
        },
    )
