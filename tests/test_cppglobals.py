"""Tests for the global-state metrics of C++ (micro-step 0.9).

mutable_globals lists the mutable variables of file, namespace and extern
scope. global_statements counts, in one function, the writes to those
variables, the calls of methods that may change them, and the static
locals that are not const. Reads do not count, and a parameter or a local
with the same name hides the global.
"""
import pytest

from uses_certifier.analyzers import cppglobals, cppmetrics, cppsyntax


def _globals_of(source):
    """mutable_globals of a source text."""
    return cppglobals.mutable_globals(cppsyntax.parse(source).root)


def _writes(body, prelude=""):
    """global_statements of the single function defined by a body, after
    a prelude of global declarations."""
    root = cppsyntax.parse(f"{prelude}\nvoid f() {{ {body} }}").root
    names = cppglobals.mutable_globals(root)
    (node,) = cppmetrics.function_nodes(root)
    return cppglobals.global_statements(node, names)


def _writes_with_signature(signature, body, prelude):
    """global_statements of one function with the given signature."""
    root = cppsyntax.parse(
        f"{prelude}\n{signature} {{ {body} }}").root
    names = cppglobals.mutable_globals(root)
    (node,) = cppmetrics.function_nodes(root)
    return cppglobals.global_statements(node, names)


# mutable_globals ------------------------------------------------------------

@pytest.mark.parametrize("source, expected", [
    ("int b; int a;", ["a", "b"]),
    ("int a, b;", ["a", "b"]),
    ("extern int x; int x;", ["x"]),
    ("int* p;", ["p"]),
    ("int& r = a;", ["r"]),
    ("const int* p;", ["p"]),
    ("int arr[3];", ["arr"]),
    ("static int s = 0;", ["s"]),
    ("RTC_DATA_ATTR int d;", ["d"]),
    ("RTC_NOINIT_ATTR int n;", ["n"]),
    ("DRAM_ATTR int c = 1;", ["c"]),
    ("thread_local int t;", ["t"]),
    ("namespace geo { int m; }", ["m"]),
    ("namespace { int hidden; }", ["hidden"]),
    ("extern \"C\" { int e; }", ["e"]),
    ("extern \"C\" int e2;", ["e2"]),
    ("struct S { int x; } g;", ["g"]),
])
def test_mutable_globals_are_listed(source, expected):
    assert _globals_of(source) == expected


@pytest.mark.parametrize("source", [
    "const int c = 1;",
    "constexpr int d = 2;",
    "static const int s = 1;",
    "thread_local const int t = 1;",
    "const int& r = a;",
    "const int* const p = 0;",
    "constexpr const char *p = \"x\";",
    "char * const q = 0;",
    "int f(int);",
    "void g() {}",
    "typedef int T;",
    "using U = int;",
    "struct S { int x; };",
    "class C { static int s; };",
    "void h() { int local; }",
], ids=lambda s: s.replace(" ", "_")[:30])
def test_constants_types_and_functions_are_not_mutable_globals(source):
    assert _globals_of(source) == []


def test_mutable_globals_are_not_taken_from_function_bodies():
    assert _globals_of("void f() { int inside = 1; }") == []


# global_statements ----------------------------------------------------------

def test_assignment_to_a_global_counts():
    assert _writes("g = 1;", "int g;") == 1


def test_compound_assignment_to_a_global_counts():
    assert _writes("g += 2;", "int g;") == 1


@pytest.mark.parametrize("body", ["g++;", "--g;"])
def test_increment_of_a_global_counts(body):
    assert _writes(body, "int g;") == 1


def test_mutating_method_call_on_a_global_counts():
    assert _writes("g.push_back(1);", "std::vector<int> g;") == 1


def test_read_only_method_call_on_a_global_does_not_count():
    assert _writes("auto n = g.size();", "std::vector<int> g;") == 0


def test_read_of_a_global_does_not_count():
    assert _writes("int x = g + 1;", "int g;") == 0


def test_write_to_a_member_of_a_global_counts():
    assert _writes("g.x = 1;", "struct S { int x; } g;") == 1


def test_static_local_that_is_not_const_counts():
    assert _writes("static int n = 0;") == 1


@pytest.mark.parametrize("body", [
    "static const int n = 0;",
    "static constexpr int n = 0;",
])
def test_static_local_const_does_not_count(body):
    assert _writes(body) == 0


def test_parameter_hides_the_global():
    assert _writes_with_signature(
        "void f(int g)", "g = 1;", "int g;") == 0


def test_local_hides_the_global():
    assert _writes("int g = 0; g = 1;", "int g;") == 0


def test_const_global_is_not_counted():
    assert _writes("g = 1;", "const int g = 0;") == 0


def test_pointer_to_const_global_is_mutable():
    assert _writes("p = 0;", "const int* p;") == 1


def test_global_without_prelude_does_not_count():
    assert _writes("x = 1;") == 0
