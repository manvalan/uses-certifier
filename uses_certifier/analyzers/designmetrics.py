# uses-cert: stamp-file GOLD 93C0-3E1F-A31A-5DCF
"""Design metrics of Python functions: practices of Code That Fits in
Your Head that a syntax tree can see.

- nondeterministic_queries: calls to a clock, a random generator or the
  keyboard in a function that returns a value (13.1.3, referential
  transparency). Commands may read them, and so may an adapter whose
  body is a single return: it is the seam that lets callers receive the
  value instead of reading it.
- boolean_validator: a function named as a validator that returns a
  bool instead of a parsed value (7.2.4, Parse, don't validate).
- feature_envy: a method that uses more features of one parameter than
  of its own object (7.2.3). Class methods are factories and are not
  measured.
- test_phase_count: blank-line separated blocks of a test function, at
  most three for Arrange Act Assert (4.2.2). Measured on tests only.
"""
import ast
from pathlib import PurePosixPath

from ..constants import (
    BOOL_TYPE,
    BOOLEAN_CALLS,
    FEATURE_ENVY_MIN_FEATURES,
    NONDETERMINISTIC_CALLS,
    NONDETERMINISTIC_MODULES,
    NONDETERMINISTIC_NAMES,
    TEST_FILE_PREFIX,
    TEST_FILE_SUFFIX,
    TEST_FOLDERS,
    TEST_PREFIX,
    VALIDATOR_WORDS,
)
from .apimetrics import WORD, own_nodes

SELF_NAMES = ("self", "cls")


# uses-cert: stamp GOLD 8039-8066-686D-F506
def design_metrics(node, is_method, lines):
    """Design metrics of a function; lines are those of the source."""
    own = list(own_nodes(node))
    return {
        "nondeterministic_queries": _nondeterministic_queries(node, own),
        "boolean_validator": _answers_with_bool(node, own),
        "feature_envy": is_method and _envies(node, own),
    }


# uses-cert: stamp GOLD CE44-D84D-275D-2BE8
def test_metrics(node, lines, relpath):
    """Arrange Act Assert metric of a test function in a test file; an
    empty dict for any other function."""
    if not (node.name.startswith(TEST_PREFIX) and is_test_file(relpath)):
        return {}
    return {"test_phase_count": phase_count(node, lines)}


# uses-cert: stamp GOLD 89A4-4CB8-E3BC-272A
def is_test_file(relpath):
    """True for test_*.py, *_test.py and files under a tests folder."""
    parts = PurePosixPath(relpath).parts
    name = parts[-1]
    return (name.startswith(TEST_FILE_PREFIX)
            or name.endswith(TEST_FILE_SUFFIX)
            or any(part in TEST_FOLDERS for part in parts[:-1]))


# uses-cert: stamp GOLD 0D23-B78D-4F73-FF13
def _nondeterministic_queries(node, own):
    """Non-deterministic calls of a function that returns a value."""
    if _is_adapter(node) or not any(_returns_value(n) for n in own):
        return 0
    return sum(1 for n in own
               if isinstance(n, ast.Call) and is_nondeterministic(n.func))


# uses-cert: stamp GOLD 8EFD-86B1-6F07-01F5
def _is_adapter(node):
    """True when the body, docstring aside, is one return statement."""
    body = node.body
    if ast.get_docstring(node) is not None:
        body = body[1:]
    return len(body) == 1 and isinstance(body[0], ast.Return)


# uses-cert: stamp GOLD 9EC9-4589-FC79-5D7B
def is_nondeterministic(func):
    """True when the called expression reads a clock, a random source or
    the user (time.time, datetime.now, random.choice, uuid4, input)."""
    names = _dotted(func)
    if len(names) < 2:
        return bool(names) and names[0] in NONDETERMINISTIC_NAMES
    return (tuple(names[-2:]) in NONDETERMINISTIC_CALLS
            or names[0] in NONDETERMINISTIC_MODULES)


# uses-cert: stamp GOLD 14A8-142A-0EF2-2EBF
def _dotted(func):
    """Names of a dotted call target (['datetime', 'now']), or [] for
    any other expression."""
    names = []
    while isinstance(func, ast.Attribute):
        names.insert(0, func.attr)
        func = func.value
    return [func.id] + names if isinstance(func, ast.Name) else []


# uses-cert: stamp GOLD B548-7BD9-4CCB-C4E7
def _returns_value(node):
    """True for a return statement with a value other than None."""
    return (isinstance(node, ast.Return) and node.value is not None
            and not (isinstance(node.value, ast.Constant)
                     and node.value.value is None))


# uses-cert: stamp GOLD FEBF-F275-AF0D-7C4E
def _answers_with_bool(node, own):
    """True for a function named as a validator that answers with a
    bool."""
    if not names_a_check(node.name):
        return False
    if _annotation_name(node.returns) == BOOL_TYPE:
        return True
    values = [n.value for n in own if _returns_value(n)]
    return bool(values) and all(_is_boolean(v) for v in values)


# uses-cert: stamp GOLD 0674-0940-46B6-549D
def names_a_check(name):
    """True when one of the words of a name says validation."""
    words = {word.lower() for word in WORD.findall(name)}
    return bool(words & VALIDATOR_WORDS)


# uses-cert: stamp GOLD 2BD3-4885-E2F7-D6E0
def _annotation_name(annotation):
    """Name of a simple return annotation (bool), or ''."""
    if isinstance(annotation, ast.Name):
        return annotation.id
    if isinstance(annotation, ast.Constant):
        return str(annotation.value)
    return ""


# uses-cert: stamp GOLD 8379-29C5-6B2A-6599
def _is_boolean(value):
    """True for an expression that can only be a bool."""
    if isinstance(value, ast.Constant):
        return isinstance(value.value, bool)
    if isinstance(value, ast.UnaryOp):
        return isinstance(value.op, ast.Not)
    if isinstance(value, ast.BoolOp):
        return all(_is_boolean(operand) for operand in value.values)
    if isinstance(value, ast.Call):
        return _dotted(value.func)[-1:] in [[n] for n in BOOLEAN_CALLS]
    return isinstance(value, ast.Compare)


# uses-cert: stamp GOLD 9F15-4FE4-3E5C-86EF
def _envies(node, own):
    """True when one parameter's features outnumber those of self and
    reach FEATURE_ENVY_MIN_FEATURES."""
    params = [a.arg for a in node.args.args + node.args.kwonlyargs]
    if not params or params[0] != SELF_NAMES[0]:
        return False
    features = _features(own, set(params))
    envied = max((len(v) for k, v in features.items()
                  if k not in SELF_NAMES), default=0)
    mine = len(features.get(params[0], ()))
    return envied >= FEATURE_ENVY_MIN_FEATURES and envied > mine


# uses-cert: stamp GOLD D16A-2EC9-9270-2593
def _features(own, names):
    """Distinct attributes used on each of the names (param.attr)."""
    found = {}
    for child in own:
        if (isinstance(child, ast.Attribute)
                and isinstance(child.value, ast.Name)
                and child.value.id in names):
            found.setdefault(child.value.id, set()).add(child.attr)
    return found


# uses-cert: stamp GOLD 2685-ADF8-A529-F88C
def phase_count(node, lines):
    """Blocks of the body of a test separated by blank lines; blank lines
    inside strings do not separate."""
    in_strings = _string_lines(node)
    numbers = range(_first_code_line(node), node.end_lineno + 1)
    blanks = {n for n in numbers
              if not lines[n - 1].strip() and n not in in_strings}
    return len([n for n in blanks if n - 1 not in blanks]) + 1


# uses-cert: stamp GOLD 10D6-0AEF-415B-51C1
def _first_code_line(node):
    """First line of the body after the docstring."""
    body = node.body
    if ast.get_docstring(node) is not None and len(body) > 1:
        body = body[1:]
    return body[0].lineno


# uses-cert: stamp GOLD 4019-5B15-CA23-912E
def _string_lines(node):
    """Line numbers inside multi-line string constants of a function."""
    return {line for child in ast.walk(node)
            if isinstance(child, ast.Constant)
            and isinstance(child.value, str)
            for line in range(child.lineno, child.end_lineno + 1)}
