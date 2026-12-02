# uses-cert: stamp-file GOLD 7399-AF71-C597-7E13
"""Metrics of the API design rules (uses-rules, rules/api-design.yaml).

They measure the parts of the API design principles that a static
analysis can see: generic operation names, swallowed errors, methods
that mix a command with a query, and hidden global state.
"""
import ast
import re

GENERIC_VERBS = frozenset({
    "process", "execute", "exec", "handle", "run", "do", "perform",
    "manage"})
GENERIC_NOUNS = frozenset({
    "data", "info", "item", "items", "stuff", "thing", "things",
    "object", "objects", "obj", "value", "values", "it", "all",
    "everything", "work", "task", "job", "action", "operation"})
GENERIC_WORDS = GENERIC_VERBS | GENERIC_NOUNS
WORD = re.compile(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])")
NESTED_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                 ast.Lambda)
EMPTY_CATCH = re.compile(r"\bcatch\s*\([^)]*\)\s*\{\s*\}")
COMMENTS = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)
SELF_NAMES = ("self", "cls")


# uses-cert: stamp GOLD F618-6210-D9A9-B71D
def is_generic_name(name):
    """True when a name is a generic verb, alone or followed only by
    generic nouns (process, handle_item, executeTask)."""
    words = [word.lower() for word in WORD.findall(name)]
    return (bool(words) and words[0] in GENERIC_VERBS
            and all(word in GENERIC_WORDS for word in words))


# uses-cert: stamp GOLD 0E84-A89F-B364-B036
def text_metrics(name, span):
    """API metrics of a function known only by its name and source lines
    (languages read through lizard)."""
    code = COMMENTS.sub("", "\n".join(span))
    return {"generic_name": is_generic_name(name),
            "swallowed_errors": len(EMPTY_CATCH.findall(code))}


# uses-cert: stamp GOLD F022-CBF5-1F01-43AB
def python_metrics(node, is_method):
    """API metrics of a Python function or method."""
    own = list(_own_nodes(node))
    return {
        "generic_name": is_generic_name(node.name),
        "swallowed_errors": sum(1 for n in own if _is_swallowed(n)),
        "global_statements": sum(1 for n in own
                                 if isinstance(n, ast.Global)),
        "mixes_command_and_query": is_method
        and not _is_dunder(node.name) and _mixes(own),
    }


# uses-cert: stamp GOLD 3C4C-4D51-A1FF-55C0
def _own_nodes(node):
    """Nodes of a function body, without those of nested functions,
    classes and lambdas."""
    pending = list(ast.iter_child_nodes(node))
    while pending:
        child = pending.pop()
        yield child
        if not isinstance(child, NESTED_SCOPES):
            pending.extend(ast.iter_child_nodes(child))


# uses-cert: stamp GOLD A85F-276D-3354-8FF0
def _is_swallowed(node):
    """True for an except handler whose body does nothing."""
    return isinstance(node, ast.ExceptHandler) and all(
        _does_nothing(stmt) for stmt in node.body)


# uses-cert: stamp GOLD 8B57-C844-CD98-A769
def _does_nothing(stmt):
    """True for pass, continue and bare constants such as ..."""
    if isinstance(stmt, ast.Expr):
        return isinstance(stmt.value, ast.Constant)
    return isinstance(stmt, (ast.Pass, ast.Continue))


# uses-cert: stamp GOLD 0315-E21A-50AF-3425
def _is_dunder(name):
    """True for special methods (__iadd__, __enter__...)."""
    return name.startswith("__") and name.endswith("__")


# uses-cert: stamp GOLD 6B52-80E1-3790-1B65
def _mixes(nodes):
    """True when the nodes both change self and return a value."""
    return (any(_changes_self(n) for n in nodes)
            and any(_returns_value(n) for n in nodes))


# uses-cert: stamp GOLD 0903-B8BF-6026-CFB3
def _changes_self(node):
    """True for self.x = ..., self.x[k] = ... and del self.x."""
    if not isinstance(getattr(node, "ctx", None), (ast.Store, ast.Del)):
        return False
    target = node.value if isinstance(node, ast.Subscript) else node
    return (isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name)
            and target.value.id in SELF_NAMES)


# uses-cert: stamp GOLD C645-950A-81E1-1DF7
def _returns_value(node):
    """True for a return of something other than None or self (fluent
    interfaces return self)."""
    if not isinstance(node, ast.Return) or node.value is None:
        return False
    value = node.value
    if isinstance(value, ast.Constant):
        return value.value is not None
    return not (isinstance(value, ast.Name) and value.id in SELF_NAMES)
