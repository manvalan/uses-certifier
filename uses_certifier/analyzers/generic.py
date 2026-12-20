# uses-cert: stamp-file GOLD 8961-ABE1-7BF1-42B6
"""Analysis of other languages through lizard."""
import re

import lizard

from .. import suppressions
from ..constants import MIN_DUPLICATE_LINES
from ..hashing import lines_digest
from ..model import Entity
from . import (apimetrics, cppdocs, cppmetrics, cppowners, cppstructure,
               cppsyntax, literals)
from .text import max_width, module_entity

SEPARATOR = re.compile(r"::|\.")


# uses-cert: stamp GOLD 2C65-DBA7-69F0-75A3
def supports(path):
    """True when lizard has a reader for the file extension."""
    return lizard.get_reader_for(str(path)) is not None


# uses-cert: stamp GOLD 6316-AFBF-38D5-BF99
def language_of(path):
    """Language name according to lizard (e.g. java, cpp, javascript)."""
    reader = lizard.get_reader_for(str(path))
    return reader.language_names[0] if reader else "unknown"


# uses-cert: stamp GOLD 2218-6BF8-0C16-F8A2
def analyze(path, text, relpath):
    """Analyse a non-Python source and return the module element."""
    module = module_entity(text, relpath, language_of(path))
    result = lizard.analyze_file.analyze_source_code(str(path), text)
    lines = text.splitlines()
    functions = [_function(f, lines, module)
                 for f in result.function_list]
    if module.language in literals.C_LIKE:
        _count_magic_numbers(module, functions, lines)
    if module.language == "cpp":
        module.children = cppstructure.build_tree(
            module, functions, cppowners.CppSource(text, path))
        _add_cpp_metrics(module, functions, text)
    else:
        module.children = _group_by_class(functions, module)
    return module


# uses-cert: stamp GOLD BD1E-833E-0DED-F7FC
def _add_cpp_metrics(module, functions, text):
    """Add max_nesting to the C++ functions, measured on the syntax tree.

    A file with syntax errors gets no nesting metric: its tree is not
    reliable, and the number of errors is reported instead.
    """
    syntax = cppsyntax.parse(text)
    if syntax.errors:
        module.metrics["parse_errors"] = len(syntax.errors)
        return
    nodes = cppmetrics.function_nodes(syntax.root)
    for func in functions:
        node = _matching_node(nodes, func)
        if node is not None:
            func.metrics.update(
                _node_metrics(node, text.encode("utf-8"), module.path))


# uses-cert: stamp GOLD 93B8-1287-6838-A545
def _node_metrics(node, source, path):
    """Metrics of one C++ function measured on its syntax node.

    is_public counts only for a definition in a header: a definition in a
    source file is never a public declaration.
    """
    return {
        "max_nesting": cppmetrics.max_nesting(node),
        "return_count": cppmetrics.return_count(node),
        "boolean_parameters": cppmetrics.boolean_parameters(node),
        "activated_objects": cppmetrics.activated_objects(node),
        "has_docstring": cppdocs.has_doc_before(node, source),
        "is_public": (cppdocs.is_header(path)
                      and cppdocs.is_public_declaration(node)),
    }


# uses-cert: stamp GOLD A18E-D7DB-7DFD-3E4A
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


# uses-cert: stamp GOLD 7AB2-4517-DE7C-4AE9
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


# uses-cert: stamp GOLD 7DF0-30DC-E401-AEF1
def _count_magic_numbers(module, functions, lines):
    """Magic numbers of every function and of the rest of the file."""
    for func in functions:
        span = lines[func.start_line - 1:func.end_line]
        func.metrics["magic_numbers"] = literals.c_like_function(span)
    module.metrics["magic_numbers"] = literals.c_like_module(
        lines, [(f.start_line, f.end_line) for f in functions])


# uses-cert: stamp GOLD F6E6-FC9C-C5FC-4323
def _body_hash(span):
    """Fingerprint of a body on its non-blank lines without indentation,
    or "" when it is too short to count as duplication."""
    lines = [line.strip() for line in span[1:] if line.strip()]
    if len(span) < MIN_DUPLICATE_LINES:
        return ""
    return lines_digest(lines)


# uses-cert: stamp GOLD EE92-367D-B153-C5F8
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


# uses-cert: stamp GOLD 815F-AC7C-6E2E-630A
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
