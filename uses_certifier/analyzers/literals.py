# uses-cert: stamp-file GOLD DCAC-A2B2-8160-65B6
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


# uses-cert: stamp GOLD 4289-1595-E476-1079
def is_trivial(value):
    """True for 0, 1 and 2 (and their negative or float forms)."""
    return abs(value) in TRIVIAL_VALUES


# uses-cert: stamp GOLD 1944-A16E-3886-9002
def python_function(node):
    """Magic numbers in a Python function, signature and decorators
    included."""
    return _python_count(ast.walk(node))


# uses-cert: stamp GOLD 7F07-B104-3731-3C1E
def python_module(tree):
    """Magic numbers of a Python module outside its functions, or 0 for
    a constants module (one without functions)."""
    if not any(isinstance(n, SCOPES) for n in ast.walk(tree)):
        return 0
    return _python_count(_outside_functions(tree))


# uses-cert: stamp GOLD 0B65-FFC1-F996-6300
def _python_count(nodes):
    """Number of non-trivial numeric constants among the nodes."""
    return sum(1 for node in nodes if _is_python_magic(node))


# uses-cert: stamp GOLD 8DC8-5369-A7FC-71B4
def _is_python_magic(node):
    """True for a numeric constant that is not trivial (bool excluded)."""
    if not isinstance(node, ast.Constant):
        return False
    value = node.value
    numeric = isinstance(value, (int, float, complex))
    return numeric and not isinstance(value, bool) and not is_trivial(value)


# uses-cert: stamp GOLD 9966-FDEE-EF29-C3F2
def _outside_functions(tree):
    """Nodes of a module that are not inside a function definition."""
    pending = [tree]
    while pending:
        node = pending.pop()
        yield node
        pending.extend(child for child in ast.iter_child_nodes(node)
                       if not isinstance(child, DEFS))


# uses-cert: stamp GOLD 8CB8-6A00-4F62-18C7
def c_like_function(span):
    """Magic numbers in the lines of a C-like function."""
    return _c_count(span)


# uses-cert: stamp GOLD 9E20-30E3-3DD8-77A1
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


# uses-cert: stamp GOLD 88FE-62AE-4EAB-C62E
def _c_count(lines):
    """Non-trivial numbers outside comments, strings and preprocessor
    directives other than #define."""
    code = "\n".join("" if DIRECTIVE.match(line) else line
                     for line in lines)
    return sum(1 for match in TOKENS.finditer(code)
               if match.lastgroup == "number"
               and not is_trivial(c_literal_value(match.group())))


# uses-cert: stamp GOLD A0F8-1291-55AC-1DFD
def c_literal_value(text):
    """Numeric value of a C, C++, Java or C# literal."""
    text = text.replace("'", "")
    if text[:2].lower() in PREFIXED:
        return int(text.rstrip(INTEGER_SUFFIX), 0)
    return float(text.rstrip(DECIMAL_SUFFIX))
