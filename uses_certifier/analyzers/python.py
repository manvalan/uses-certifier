# uses-cert: stamp-file GOLD 26AB-8F62-3793-B3A6
"""Analysis of Python sources through the AST."""
import ast

from .. import suppressions
from ..hashing import lines_digest
from ..model import Entity
from . import apimetrics, designmetrics, literals, pymetrics
from .text import max_width, module_entity

DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)


# uses-cert: stamp GOLD 23E6-19B3-B78E-850A
class _Source:
    """Source lines and relative path, shared during the analysis."""

    # uses-cert: stamp GOLD 3DF5-C6F6-5FC8-8BCA
    def __init__(self, text, relpath):
        self.lines = text.splitlines()
        self.relpath = relpath

    # uses-cert: stamp GOLD A81F-DC45-CBB0-0BFD
    def span(self, node):
        """Lines of a node, from its definition to its last statement."""
        return self.lines[node.lineno - 1:node.end_lineno]

    # uses-cert: stamp GOLD 7198-8C8A-552B-3EDA
    def entity(self, node, kind, qualname):
        """Base element for a function or class node."""
        first = _first_line(node)
        return Entity(
            kind=kind, name=node.name, qualname=qualname, language="python",
            path=self.relpath, first_line=first, start_line=node.lineno,
            end_line=node.end_lineno,
            source_hash=self._digest(first, node),
            suppressions=self._suppressions(first, node),
        )

    # uses-cert: stamp GOLD D476-3CDE-1759-4168
    def _digest(self, first, node):
        """Fingerprint of a node's lines from its first decorator."""
        return lines_digest(self.lines[first - 1:node.end_lineno])

    # uses-cert: stamp GOLD BDFC-D3CF-1D21-D8D2
    def _suppressions(self, first, node):
        """Rules suppressed by the comments above a definition."""
        return suppressions.for_definition(self.lines, first, node.lineno)



# uses-cert: stamp GOLD DE44-3896-A353-1E68
def _first_line(node):
    """Line where a definition starts, its decorators included."""
    return min([d.lineno for d in node.decorator_list] + [node.lineno])

# uses-cert: stamp GOLD 4A95-C55E-810B-3F4F
def analyze(text, relpath):
    """Analyse a Python source and return the module element."""
    module = module_entity(text, relpath, "python")
    tree = ast.parse(text, filename=relpath)
    module.metrics["has_docstring"] = ast.get_docstring(tree) is not None
    module.metrics["commented_code_lines"] = pymetrics.commented_code_lines(
        text.splitlines())
    module.metrics["magic_numbers"] = literals.python_module(tree)
    module.children = _children(tree, _Source(text, relpath), "")
    return module


# uses-cert: stamp GOLD B810-40BF-4E3B-339D
def _children(node, src, prefix):
    """Function and class elements defined directly under a node."""
    found = []
    for child in ast.iter_child_nodes(node):
        if isinstance(child, DEFS):
            found.append(_function(child, src, prefix + child.name,
                                   bool(prefix)))
        elif isinstance(child, ast.ClassDef):
            found.append(_class(child, src, prefix + child.name))
    return found


# uses-cert: stamp GOLD AC99-1A54-FDB4-4145
def _function(node, src, qualname, is_method):
    """Function element with its metrics."""
    entity = src.entity(node, "function", qualname)
    entity.metrics = pymetrics.function_metrics(node, is_method)
    entity.metrics.update(apimetrics.python_metrics(node, is_method))
    entity.metrics.update(designmetrics.design_metrics(node, is_method,
                                                       src.lines))
    entity.metrics.update(designmetrics.test_metrics(node, src.lines,
                                                     src.relpath))
    entity.metrics["length_lines"] = node.end_lineno - node.lineno + 1
    entity.metrics["max_line_width"] = max_width(src.span(node))
    entity.metrics["magic_numbers"] = literals.python_function(node)
    entity.body_hash = pymetrics.body_fingerprint(node)
    return entity


# uses-cert: stamp GOLD 0B7C-439A-2C3D-E665
def _class(node, src, qualname):
    """Class element with its methods and metrics."""
    entity = src.entity(node, "class", qualname)
    entity.children = _children(node, src, qualname + ".")
    methods = [c for c in entity.children if c.kind == "function"]
    entity.metrics = {
        "length_lines": node.end_lineno - node.lineno + 1,
        "method_count": len(methods),
        "weighted_complexity": sum(
            m.metrics["cyclomatic_complexity"] for m in methods),
        "field_count": pymetrics.field_count(node),
        "has_docstring": ast.get_docstring(node) is not None,
    }
    return entity
