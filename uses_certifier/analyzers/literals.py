# uses-cert: stamp-file GOLD B2EE-34C0-D261-9FA9
"""Magic number detection (uses-rules CC-013 and CC-014).

A magic number is a numeric literal other than 0, 1 and 2 (in any
notation: 2.0, 0x0, 1u, -1). Values belong in constants files, so:

- inside a function every non-trivial literal counts;
- outside functions, literals count only in files that also define
  functions. A file that defines no function at all (a Python module of
  constants, a C or C++ header of constexpr values) is a constants file
  and may hold literals.
"""
import ast
import re

TRIVIAL_VALUES = frozenset({0, 1, 2})
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = DEFS + (ast.Lambda,)
# Languages whose comments, strings and numbers follow the C syntax.
C_LIKE = frozenset({"cpp", "java", "csharp", "objectivec"})
TOKENS = re.compile(
    r"(?P<comment>//[^\n]*|/\*.*?\*/)"
    r'|(?P<raw>R"(?P<tag>[^(\s]{0,16})\(.*?\)(?P=tag)")'
    r'|(?P<string>"(?:\\.|[^"\\\n])*")'
    r"|(?P<number>(?<![\w.])(?:0[xX][0-9a-fA-F']+|0[bB][01']+"
    r"|(?:\d[\d']*(?:\.[\d']*)?|\.\d[\d']*)(?:[eE][+-]?\d+)?)"
    r"[uUlLfFzZ]*)"
    r"|(?P<char>'(?:\\.|[^'\\\n])+')",
    re.DOTALL)
DIRECTIVE = re.compile(r"^\s*#(?!\s*define\b)")
DECIMAL_SUFFIX = "uUlLfFzZ"
INTEGER_SUFFIX = "uUlLzZ"
PREFIXED = ("0x", "0b")


# uses-cert: stamp GOLD 72B9-0FD6-B7A9-0822
def is_trivial(value):
    """True for 0, 1 and 2 (and their negative or float forms)."""
    return abs(value) in TRIVIAL_VALUES


# uses-cert: stamp GOLD 8452-8B9E-0B85-E8DF
def python_function(node):
    """Magic numbers in a Python function, signature and decorators
    included."""
    return _python_count(ast.walk(node))


# uses-cert: stamp GOLD 1910-0D26-E34E-4A77
def python_module(tree):
    """Magic numbers of a Python module outside its functions, or 0 for
    a constants module (one without functions)."""
    if not any(isinstance(n, SCOPES) for n in ast.walk(tree)):
        return 0
    return _python_count(_outside_functions(tree))


# uses-cert: stamp GOLD 31A9-1629-6E4F-08BE
def _python_count(nodes):
    """Number of non-trivial numeric constants among the nodes."""
    return sum(1 for node in nodes if _is_python_magic(node))


# uses-cert: stamp GOLD C747-949A-7A4C-7F69
def _is_python_magic(node):
    """True for a numeric constant that is not trivial (bool excluded)."""
    if not isinstance(node, ast.Constant):
        return False
    value = node.value
    numeric = isinstance(value, (int, float, complex))
    return numeric and not isinstance(value, bool) and not is_trivial(value)


# uses-cert: stamp GOLD B1B6-6E2B-04E4-F824
def _outside_functions(tree):
    """Nodes of a module that are not inside a function definition."""
    pending = [tree]
    while pending:
        node = pending.pop()
        yield node
        pending.extend(child for child in ast.iter_child_nodes(node)
                       if not isinstance(child, DEFS))


# uses-cert: stamp GOLD CEFA-FAE6-3603-8AD7
def c_like_function(span):
    """Magic numbers in the lines of a C-like function."""
    return _c_count(span)


# uses-cert: stamp GOLD B8F3-F87A-BFC6-E687
def c_like_module(lines, spans):
    """Magic numbers of a C-like file outside its functions, or 0 for a
    constants file (one without function bodies). spans holds the
    (first, last) line numbers, from 1, of every function."""
    if not spans:
        return 0
    outside = list(lines)
    for first, last in spans:
        outside[first - 1:last] = [""] * (last - first + 1)
    return _c_count(outside)


# uses-cert: stamp GOLD 8C76-A15F-7799-6A04
def _c_count(lines):
    """Non-trivial numbers outside comments, strings and preprocessor
    directives other than #define."""
    code = "\n".join("" if DIRECTIVE.match(line) else line
                     for line in lines)
    return sum(1 for match in TOKENS.finditer(code)
               if match.lastgroup == "number"
               and not is_trivial(c_literal_value(match.group())))


# uses-cert: stamp GOLD EEAD-ADDD-B438-5CD8
def c_literal_value(text):
    """Numeric value of a C, C++, Java or C# literal."""
    text = text.replace("'", "")
    if text[:2].lower() in PREFIXED:
        return int(text.rstrip(INTEGER_SUFFIX), 0)
    return float(text.rstrip(DECIMAL_SUFFIX))
