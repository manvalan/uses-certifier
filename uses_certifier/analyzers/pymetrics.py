# uses-cert: stamp-file GOLD 3E30-3942-FAB9-1980
"""Metrics computed on the AST of Python functions and classes."""
import ast

from .. import markers
from ..constants import MIN_DUPLICATE_LINES
from ..hashing import digest

BRANCHES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp,
            ast.ExceptHandler, ast.comprehension, ast.match_case)
BLOCKS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With,
          ast.AsyncWith, ast.Try, ast.Match)
NESTED_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
               ast.Lambda)
SELF_NAMES = ("self", "cls")


# uses-cert: stamp GOLD 9F00-2927-3478-0C6C
def function_metrics(node, is_method):
    """Every AST metric of a function."""
    params = _parameters(node, is_method)
    return {
        "cyclomatic_complexity": cyclomatic_complexity(node),
        "parameter_count": len(params),
        "boolean_parameters": _boolean_parameters(node),
        "max_nesting": max_nesting(node.body),
        "activated_objects": activated_objects(node, params),
        "return_count": _count(node, ast.Return),
        "bare_except_count": sum(
            1 for n in ast.walk(node)
            if isinstance(n, ast.ExceptHandler) and n.type is None),
        "has_docstring": ast.get_docstring(node) is not None,
    }


# uses-cert: stamp GOLD 5272-1FFA-EAB7-F28E
def cyclomatic_complexity(node):
    """McCabe complexity: one plus every decision point."""
    total = 1
    for child in ast.walk(node):
        if isinstance(child, BRANCHES):
            total += 1 + len(getattr(child, "ifs", []))
        elif isinstance(child, ast.BoolOp):
            total += len(child.values) - 1
    return total


# uses-cert: stamp GOLD 8FF2-0514-52EC-F671
def max_nesting(body, depth=0):
    """Maximum depth of nested blocks (if, for, while, with, try)."""
    deepest = depth
    for stmt in body:
        if isinstance(stmt, NESTED_DEFS) or not isinstance(stmt, BLOCKS):
            continue
        for block in _blocks(stmt):
            deepest = max(deepest, max_nesting(block, depth + 1))
    return deepest


# uses-cert: stamp GOLD 374B-8BDC-70A3-F3A2
def _blocks(stmt):
    """Nested bodies of a compound statement (elif stays at the level of
    its if)."""
    if isinstance(stmt, ast.If) and _is_elif(stmt.orelse):
        return [stmt.body] + _blocks(stmt.orelse[0])
    if isinstance(stmt, ast.Match):
        return [case.body for case in stmt.cases]
    return _bodies(stmt)


# uses-cert: stamp GOLD 17C7-414C-8BED-F502
def _bodies(stmt):
    """Non-empty body, else, finally and exception handlers."""
    names = ("body", "orelse", "finalbody")
    found = [getattr(stmt, name, []) for name in names]
    found += [handler.body for handler in getattr(stmt, "handlers", [])]
    return [body for body in found if body]


# uses-cert: stamp GOLD 4034-C771-C130-1569
def _is_elif(orelse):
    """True when the else branch holds only another if (an elif)."""
    return len(orelse) == 1 and isinstance(orelse[0], ast.If)


# uses-cert: stamp GOLD A111-46F9-FA1A-C473
def activated_objects(node, params):
    """Parameters, local variables and self fields used by the function.

    Comprehension variables, which live only inside their expression, and
    calls to self methods do not count.
    """
    names = set(params)
    skipped = _comprehension_targets(node) | _self_calls(node)
    for child in ast.walk(node):
        if id(child) in skipped:
            continue
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            names.add(child.id)
        elif _is_self_attribute(child):
            names.add("self." + child.attr)
    return len(names)


# uses-cert: stamp GOLD E6C8-9523-F065-6D1C
def _comprehension_targets(node):
    """Identities of names used as comprehension variables."""
    return {id(name) for comp in ast.walk(node)
            if isinstance(comp, ast.comprehension)
            for name in ast.walk(comp.target)}


# uses-cert: stamp GOLD 12F2-199B-73FB-241E
def _self_calls(node):
    """Identities of self.method expressions used as calls."""
    return {id(call.func) for call in ast.walk(node)
            if isinstance(call, ast.Call) and _is_self_attribute(call.func)}


# uses-cert: stamp GOLD 5B30-5797-AED0-E5C0
def field_count(node):
    """Class fields: class attributes and assigned self attributes."""
    fields = {t.id for stmt in node.body for t in _class_targets(stmt)}
    for child in ast.walk(node):
        if _is_self_attribute(child) and isinstance(child.ctx, ast.Store):
            fields.add(child.attr)
    return len(fields)


# uses-cert: stamp GOLD 6FA9-9C02-81CF-8D87
def _class_targets(stmt):
    """Names assigned directly in the class body."""
    if isinstance(stmt, ast.AnnAssign):
        targets = [stmt.target]
    elif isinstance(stmt, ast.Assign):
        targets = stmt.targets
    else:
        targets = []
    return [t for t in targets if isinstance(t, ast.Name)]


# uses-cert: stamp GOLD 5330-4EAF-DA7A-7D08
def _is_self_attribute(node):
    """True for expressions such as self.field."""
    return (isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id in SELF_NAMES)


# uses-cert: stamp GOLD 1B3A-C9C7-2611-9A9C
def _parameters(node, is_method):
    """Parameter names, without self or cls for methods."""
    args = node.args
    every = args.posonlyargs + args.args + args.kwonlyargs
    every += [a for a in (args.vararg, args.kwarg) if a]
    names = [a.arg for a in every]
    if is_method and names and names[0] in SELF_NAMES:
        names = names[1:]
    return names


# uses-cert: stamp GOLD 1697-BF20-6362-3919
def _boolean_parameters(node):
    """Parameters with a boolean default or annotated as bool."""
    args = node.args
    positional = args.posonlyargs + args.args
    defaults = [None] * (len(positional) - len(args.defaults)) + args.defaults
    pairs = list(zip(positional, defaults))
    pairs += list(zip(args.kwonlyargs, args.kw_defaults))
    return sum(1 for arg, default in pairs if _is_boolean(arg, default))


# uses-cert: stamp GOLD 544D-BFD1-20DC-357B
def _is_boolean(arg, default):
    """True when the parameter is a boolean flag."""
    annotated = isinstance(arg.annotation, ast.Name) and \
        arg.annotation.id == "bool"
    defaulted = isinstance(default, ast.Constant) and \
        isinstance(default.value, bool)
    return annotated or defaulted


# uses-cert: stamp GOLD B7B9-17AA-53C3-5B76
def _count(node, kind):
    """Number of nodes of a given type inside the function."""
    return sum(1 for child in ast.walk(node) if isinstance(child, kind))


CODE_STATEMENTS = (ast.Assign, ast.AugAssign, ast.Return, ast.Import,
                   ast.ImportFrom, ast.Raise, ast.Delete, ast.For,
                   ast.While, ast.If, ast.With, ast.Try)


# uses-cert: stamp GOLD 2AE7-49DC-0942-61A3
def body_fingerprint(node):
    """Fingerprint of a function body (without docstring) on its syntax
    tree, or "" when the function is too short to count as duplication."""
    if node.end_lineno - node.lineno + 1 < MIN_DUPLICATE_LINES:
        return ""
    body = node.body
    if ast.get_docstring(node) is not None:
        body = body[1:]
    return digest(ast.dump(ast.Module(body=body, type_ignores=[])))


# uses-cert: stamp GOLD B5EE-4F17-28F6-FCEB
def commented_code_lines(lines):
    """Number of comment lines that contain Python code."""
    return sum(1 for line in lines if _is_commented_code(line.strip()))


# uses-cert: stamp GOLD 4476-8C52-C706-6043
def _is_commented_code(text):
    """True for a full-line comment whose content parses as a statement."""
    if not text.startswith("#") or markers.kind(text):
        return False
    try:
        tree = ast.parse(text.lstrip("#").strip())
    except SyntaxError:
        return False
    return any(_is_code(statement) for statement in tree.body)


# uses-cert: stamp GOLD A685-F37B-AC71-84AE
def _is_code(statement):
    """True for statements that are clearly code, not prose."""
    if isinstance(statement, ast.Expr):
        return isinstance(statement.value, ast.Call)
    return isinstance(statement, CODE_STATEMENTS)
