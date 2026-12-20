"""Tests for the C++ nesting metric measured on the tree-sitter tree.

The rules mirror uses_certifier.analyzers.pymetrics.max_nesting: the
function body is depth 0, every nested block adds one level, an else if
stays at the level of its if, and nested functions, classes and lambdas
are not traversed.
"""
from pathlib import Path

import pytest

import lizard

from uses_certifier import analyzers
from uses_certifier.analyzers import cppmetrics, cppsyntax

FIXTURES = Path(__file__).parent / "fixtures" / "cpp"

NESTING_CASES = [
    ("flat", "void f() { x(); }", 0),
    ("one_if", "void f() { if (a) { x(); } }", 1),
    ("for_if_if", "void f() { for (int i = 0; i < n; ++i) "
                  "{ if (a) { if (b) { x(); } } } }", 3),
    ("else_if_chain", "void f() { if (a) {} else if (b) {} "
                      "else if (c) {} }", 1),
    ("if_else", "void f() { if (a) {} else { x(); } }", 1),
    ("switch_if", "void f() { switch (k) { case 1: if (a) {} break; } }",
     2),
    ("default_if", "void f() { switch (k) { default: if (a) {} } }", 2),
    ("try_if", "void f() { try { if (a) {} } catch (int e) {} }", 2),
    ("catch_if", "void f() { try {} catch (int e) { if (a) {} } }", 2),
    ("lambda_if_not_counted",
     "void f() { auto g = [](int a) { if (a) {} }; }", 0),
    ("braceless_if_in_if", "void f() { if (a) if (b) x(); }", 2),
    ("while_do", "void f() { while (a) { do { x(); } while (b); } }", 2),
    ("range_for_if", "void f() { for (auto v : xs) { if (v) {} } }", 2),
    ("method_in_class_in_header",
     "class A { public: void m() { if (a) { if (b) {} } } };", 2),
    ("extern_c", 'extern "C" void app_main(void) '
                 "{ for (;;) { if (x) {} } }", 2),
]


def _nesting_values(text):
    root = cppsyntax.parse(text).root
    return [cppmetrics.max_nesting(node)
            for node in cppmetrics.function_nodes(root)]


@pytest.mark.parametrize(
    "text, expected",
    [(text, expected) for _, text, expected in NESTING_CASES],
    ids=[name for name, _, _ in NESTING_CASES],
)
def test_max_nesting_of_each_construct(text, expected):
    assert _nesting_values(text) == [expected]


def test_function_nodes_finds_functions_in_scopes():
    text = ("namespace n { void a() {} }\n"
            "class C { void b() {} };\n"
            'extern "C" void c() {}\n'
            "template <typename T> T d(T v) { return v; }\n")
    root = cppsyntax.parse(text).root
    assert len(cppmetrics.function_nodes(root)) == 4


def test_function_nodes_skips_functions_nested_in_functions():
    text = "void outer() { auto g = [](int a) { return a; }; }\n"
    root = cppsyntax.parse(text).root
    assert len(cppmetrics.function_nodes(root)) == 1


def test_shapes_cpp_nesting_per_function():
    path = FIXTURES / "shapes.cpp"
    module = analyzers.analyze(path, path.read_text(encoding="utf-8"),
                               "shapes.cpp")
    actual = [(f.qualname, f.metrics["max_nesting"])
              for f in module.walk() if f.kind == "function"]
    assert actual == [
        ("geo::Shape::area", 0),
        ("geo::Shape::scale", 3),
        ("geo::Shape::write(int)", 0),
        ("geo::Shape::write(const char*)", 0),
        ("geo::is_valid", 1),
        ("geo::configure_pin", 0),
        ("app_main", 0),
    ]


def test_source_with_parse_errors_has_no_nesting_metric():
    text = "void f() {\n  if (a) {\n    int x = ;\n  }\n}\n"
    module = analyzers.analyze(Path("broken.cpp"), text, "broken.cpp")
    assert module.metrics["parse_errors"] > 0
    functions = [f for f in module.walk() if f.kind == "function"]
    assert functions
    assert all("max_nesting" not in f.metrics for f in functions)


def test_agrees_with_lizard_nd_on_shapes_cpp():
    """Comparison with lizard's ND extension (lizardnd, -END).

    lizard reports max_nesting_depth for each function. On shapes.cpp the
    values agree function by function, so no difference is documented.
    Where they differ, the tree-sitter value is the one used.
    """
    path = FIXTURES / "shapes.cpp"
    reports = list(lizard.analyze(
        [str(path)], exts=lizard.get_extensions(["ND"])))
    lizard_by_line = {fn.start_line: fn.max_nesting_depth
                      for report in reports for fn in report.function_list}
    module = analyzers.analyze(path, path.read_text(encoding="utf-8"),
                               "shapes.cpp")
    ours_by_line = {f.start_line: f.metrics["max_nesting"]
                    for f in module.walk() if f.kind == "function"}
    assert ours_by_line == lizard_by_line
    assert sorted(ours_by_line.values()) == [0, 0, 0, 0, 0, 1, 3]


RETURN_CASES = [
    ("no_return", "void f() { x(); }", 0),
    ("one_return", "int f() { return 1; }", 1),
    ("three_returns",
     "int f(int a) { if (a) { return 1; } if (a) { return 2; } return 3; }",
     3),
    ("lambda_return_ignored",
     "int f() { auto g = [](){ return 1; }; return 0; }", 1),
    ("co_return_not_counted", "Task f() { co_return 1; }", 0),
]

BOOLEAN_PARAMETER_CASES = [
    ("bool_value", "void f(bool a) {}", 1),
    ("const_bool", "void f(const bool a) {}", 1),
    ("bool_reference", "void f(bool& a) {}", 1),
    ("bool_default_false", "void f(bool flag = false) {}", 1),
    ("int_default_true", "void f(int a = true) {}", 0),
    ("bool_pointer", "void f(bool* p) {}", 0),
    ("bool_array", "void f(bool a[2]) {}", 0),
    ("vector_of_bool", "void f(std::vector<bool> v) {}", 0),
    ("optional_of_bool", "void f(std::optional<bool> o) {}", 0),
    ("two_bools", "void f(bool a, bool b) {}", 2),
    ("bool_function_pointer", "void f(bool (*cb)(bool)) {}", 0),
    ("bool_method_in_class", "class C { public: void m(bool a) {} };", 1),
    ("bool_return_type_only", "bool f(int a) { return true; }", 0),
]


def _values(text, metric):
    root = cppsyntax.parse(text).root
    return [metric(node) for node in cppmetrics.function_nodes(root)]


@pytest.mark.parametrize(
    "text, expected",
    [(text, expected) for _, text, expected in RETURN_CASES],
    ids=[name for name, _, _ in RETURN_CASES],
)
def test_return_count(text, expected):
    assert _values(text, cppmetrics.return_count) == [expected]


@pytest.mark.parametrize(
    "text, expected",
    [(text, expected) for _, text, expected in BOOLEAN_PARAMETER_CASES],
    ids=[name for name, _, _ in BOOLEAN_PARAMETER_CASES],
)
def test_boolean_parameters(text, expected):
    values = _values(text, cppmetrics.boolean_parameters)
    assert values == [expected]


def test_shapes_cpp_return_and_boolean_counts_per_function():
    path = FIXTURES / "shapes.cpp"
    module = analyzers.analyze(path, path.read_text(encoding="utf-8"),
                               "shapes.cpp")
    actual = [(f.qualname, f.metrics["return_count"],
               f.metrics["boolean_parameters"])
              for f in module.walk() if f.kind == "function"]
    assert actual == [
        ("geo::Shape::area", 1, 0),
        ("geo::Shape::scale", 0, 0),
        ("geo::Shape::write(int)", 0, 0),
        ("geo::Shape::write(const char*)", 0, 0),
        ("geo::is_valid", 2, 1),
        ("geo::configure_pin", 0, 0),
        ("app_main", 0, 0),
    ]


ACTIVATED_OBJECT_CASES = [
    ("empty_no_params", "void f() {}", 0),
    ("two_params_one_local",
     "void f(int a, int b) { int c = a + b; }", 3),
    ("same_name_in_two_scopes",
     "void f() { { int x = 1; } { int x = 2; } }", 1),
    ("this_field_used_twice",
     "class C { void f() { this->a = 1; g(this->a); } };", 1),
    ("this_method_call_not_counted",
     "class C { void f() { this->g(); } };", 0),
    ("range_for_variable_counts",
     "void f(std::vector<int> xs) { for (auto v : xs) {} }", 2),
    ("if_initializer_counts", "void f() { if (int k = g(); k) {} }", 1),
    ("for_initializer_counts",
     "void f() { for (int i = 0; i < n; ++i) {} }", 1),
    ("structured_binding_counts", "void f() { auto [u, v] = p; }", 2),
    ("lambda_locals_not_counted",
     "void f() { auto g = [](int a) { int b = a; }; }", 1),
    ("unnamed_params_count_zero", "void f(int, bool) {}", 0),
    ("pointer_and_reference_params",
     "void f(int *p, bool &r) {}", 2),
    ("pointer_local_counts", "void f() { int *q = nullptr; }", 1),
    ("deref_this_field_not_counted",
     "class C { void f() { (*this).a = 1; } };", 0),
]


@pytest.mark.parametrize(
    "text, expected",
    [(text, expected) for _, text, expected in ACTIVATED_OBJECT_CASES],
    ids=[name for name, _, _ in ACTIVATED_OBJECT_CASES],
)
def test_activated_objects(text, expected):
    values = _values(text, cppmetrics.activated_objects)
    assert values == [expected]


FIELD_CASES = [
    ("bare_field_counts_one", "int Foo::get() { return value_; }",
     {"value_"}, 1),
    ("out_of_line_member_is_one",
     "int Foo::get() { return value_ + 1; }", {"value_"}, 1),
    ("param_shadows_field", "int Foo::get(int value_) { return value_; }",
     {"value_"}, 1),
    ("local_shadows_field",
     "int Foo::get() { int value_ = 1; return value_; }", {"value_"}, 1),
    ("bare_and_this_same_name",
     "int Foo::get() { return this->a + a; }", {"a"}, 1),
    ("two_distinct_fields", "int Foo::get() { return a + b + a; }",
     {"a", "b"}, 2),
    ("param_and_field", "int Foo::set(int v) { return v + a; }",
     {"a"}, 2),
    ("member_access_not_counted", "int Foo::get() { return obj.a; }",
     {"a"}, 0),
    ("called_name_not_counted", "int Foo::get() { return a(); }",
     {"a"}, 0),
    ("field_in_lambda_not_counted",
     "int Foo::get() { auto g = [this]() { return a; }; return 0; }",
     {"a"}, 1),
    ("no_fields_no_change", "int Foo::get() { return a; }", set(), 0),
]


@pytest.mark.parametrize(
    "text, fields, expected",
    [(text, fields, expected) for _, text, fields, expected in FIELD_CASES],
    ids=[name for name, _, _, _ in FIELD_CASES],
)
def test_bare_field_names_count_as_this_fields(text, fields, expected):
    values = _values(text, lambda node: cppmetrics.activated_objects(
        node, frozenset(fields)))
    assert values == [expected]


def test_activated_objects_of_out_of_line_member_is_one():
    text = "int Foo::get() { return value_ + 1; }"
    values = _values(text, lambda node: cppmetrics.activated_objects(
        node, frozenset({"value_"})))
    assert values == [1]


def test_shapes_cpp_activated_objects_per_function():
    path = FIXTURES / "shapes.cpp"
    module = analyzers.analyze(path, path.read_text(encoding="utf-8"),
                               "shapes.cpp")
    actual = [(f.qualname, f.metrics["activated_objects"])
              for f in module.walk() if f.kind == "function"]
    # The fields of Shape (width, height, colour) are wired in from the
    # header, so area, scale and write(int) use them as activated objects.
    assert actual == [
        ("geo::Shape::area", 2),
        ("geo::Shape::scale", 4),
        ("geo::Shape::write(int)", 2),
        ("geo::Shape::write(const char*)", 1),
        ("geo::is_valid", 1),
        ("geo::configure_pin", 0),
        ("app_main", 0),
    ]
