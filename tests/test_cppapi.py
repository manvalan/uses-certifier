"""Tests for the swallowed_errors metric of C++ functions (micro-step 0.8).

A swallowed error is one of three things: a catch clause with an empty
body, an ESP-IDF call whose error-code result is discarded as a statement,
or the same call cast to void. Calls to ESP-IDF functions that return void
are not errors, so they are not counted. Lambdas and nested functions are
not walked.
"""
import pytest

from uses_certifier.analyzers import cppapi, cppsyntax, cppmetrics, espidf


def _swallowed(body):
    """swallowed_errors of the single function defined by a body text."""
    root = cppsyntax.parse(f"void f() {{ {body} }}").root
    (node,) = cppmetrics.function_nodes(root)
    return cppapi.swallowed_errors(node)


def _swallowed_in_catch(catch_body):
    """swallowed_errors of a function with try and an empty-or-not catch."""
    return _swallowed(f"try {{ x(); }} catch (...) {{\n{catch_body}\n}}")


DISCARDED_ERROR_CASES = [
    ("discarded_esp_call", "gpio_set_level(1, 0);", 1),
    ("two_discarded_calls", "gpio_set_level(1, 0); i2c_master_stop(h);", 2),
    ("cast_to_void_esp_call", "(void)esp_wifi_stop();", 1),
    ("assigned_to_variable", "esp_err_t e = gpio_set_level(1, 0);", 0),
    ("compared_to_ok", "if (gpio_set_level(1, 0) != ESP_OK) { x(); }", 0),
    ("returned_to_caller", "return esp_foo();", 0),
    ("error_check_macro", "ESP_ERROR_CHECK(gpio_set_level(1, 0));", 0),
    ("error_check_without_abort",
     "ESP_ERROR_CHECK_WITHOUT_ABORT(gpio_set_level(1, 0));", 0),
    ("not_an_esp_prefix", "foo();", 0),
    ("method_with_esp_name", "obj.esp_x();", 0),
    ("pointer_method_with_esp_name", "obj->esp_x();", 0),
    ("qualified_name_is_not_matched", "std::esp_x();", 0),
    ("known_void_function", "esp_restart();", 0),
    ("cast_to_void_of_known_void_function", "(void)esp_restart();", 0),
    ("lambda_call_not_counted",
     "auto g = [](){ gpio_set_level(1, 0); };", 0),
    ("cast_of_variable_not_counted", "(void)text;", 0),
    ("known_void_function_with_arguments", 'esp_system_abort("x");', 0),
]


@pytest.mark.parametrize(
    "body, expected",
    [(body, expected) for _, body, expected in DISCARDED_ERROR_CASES],
    ids=[name for name, _, _ in DISCARDED_ERROR_CASES],
)
def test_discarded_error_calls(body, expected):
    assert _swallowed(body) == expected


def test_empty_catch_is_swallowed():
    assert _swallowed_in_catch("") == 1


def test_catch_with_statement_is_not_swallowed():
    assert _swallowed_in_catch("x();") == 0


def test_catch_with_only_a_comment_is_swallowed():
    # A comment is not a statement: "nothing to do" still swallows.
    assert _swallowed_in_catch("// nothing to do") == 1
    assert _swallowed_in_catch("/* ignored on purpose */") == 1


def test_empty_catch_and_discarded_error_add_up():
    assert _swallowed("gpio_set_level(1, 0); "
                      "try { x(); } catch (...) {}") == 2


def test_function_without_errors_has_none():
    assert _swallowed("int a = 1; x();") == 0


def test_error_prefixes_are_constants():
    from uses_certifier import constants

    assert constants.CPP_ERROR_PREFIXES == (
        "esp_", "nvs_", "gpio_", "i2c_", "spi_", "uart_", "i2s_")
    assert "esp_restart" in espidf.void_functions()
    assert "esp_wifi_stop" not in espidf.void_functions()


# mixes_command_and_query (micro-step 0.9, AD-002) ---------------------------

def _mixes(source, fields):
    """mixes_command_and_query of the single function defined by source."""
    root = cppsyntax.parse(source).root
    (node,) = cppmetrics.function_nodes(root)
    return cppapi.mixes_command_and_query(node, frozenset(fields))


@pytest.mark.parametrize("source", [
    "class C { int n_; void set(int v) { n_ = v; } };",
    "class C { int n_; int get() const { return n_; } };",
    "class C { int n_; int get() { return n_; } };",
    "class C { int n_; int peek() const { n_ = 1; return n_; } };",
    "class C { int n_; esp_err_t set(int v) { n_ = v; return ESP_OK; } };",
    "class C { int n_; std::expected<void, int> set(int v) { "
    "n_ = v; return {}; } };",
    "class C { int n_; ParseError set(int v) { n_ = v; return {}; } };",
    "class C { int n_; C& operator=(const C& o) { n_ = o.n_; "
    "return *this; } };",
    "class C { int n_; C() { n_ = 0; } };",
    "class C { int n_; int f() { int n_ = 0; n_ = 1; return n_; } };",
], ids=[
    "setter_void", "getter_const", "getter_plain", "const_writes_no_mutable",
    "esp_err_setter", "expected_void_setter", "error_suffix_setter",
    "assignment_operator_returns_this", "constructor",
    "local_hides_field",
])
def test_command_or_query_only_is_not_mixed(source):
    assert _mixes(source, {"n_"}) is False


def test_increment_that_returns_the_new_value_mixes():
    source = "class C { int n_; int next() { return ++n_; } };"
    assert _mixes(source, {"n_"}) is True


def test_bool_result_with_a_write_mixes():
    source = "class C { int n_; bool bump() { n_++; return true; } };"
    assert _mixes(source, {"n_"}) is True


def test_write_through_this_mixes():
    source = "class C { int n_; int next() { return ++this->n_; } };"
    assert _mixes(source, set()) is True


def test_mutable_member_written_in_const_method_mixes():
    source = ("class C { mutable int c_; "
              "int count() const { return ++c_; } };")
    assert _mixes(source, {"c_"}) is True


def test_out_of_line_method_that_writes_a_field_mixes():
    source = "int C::next() { return ++n_; }"
    assert _mixes(source, {"n_"}) is True


# commented_code_lines (micro-step 0.9, CC-012) ------------------------------

def _commented(text):
    """commented_code_lines of a source text."""
    root = cppsyntax.parse(text).root
    return cppapi.commented_code_lines(root, text.encode("utf-8"))


@pytest.mark.parametrize("text, expected", [
    ("// x = 1;", 1),
    ("// return 0;", 1),
    ("/* x = 1; */", 1),
    ("/*\n * a = 1;\n * b = 2;\n */", 2),
    ("// questo e' un commento", 0),
    ("// Use the API; it is good", 0),
    ("// x = 1", 0),
    ("// int f() {", 0),
    ("/// doc;", 0),
    ("//! doc;", 0),
    ("/** return x; */", 0),
    ("// @code\n// int a = 1;\n// @endcode", 0),
    ("// ```\n// int a = 1;\n// ```", 0),
    ("// namespace foo }", 0),
    ("// end of namespace foo }", 0),
    ("// }", 0),
])
def test_commented_code_lines(text, expected):
    assert _commented(text) == expected


def test_const_method_returning_a_reference_is_const():
    # Regression (micro-step 0.9): the declarator of a function that returns
    # a reference is a reference_declarator that wraps the function declarator.
    source = "class C { int n_; int& get() const { return n_; } };"
    root = cppsyntax.parse(source).root
    (node,) = cppmetrics.function_nodes(root)
    assert cppmetrics.is_const_method(node) is True
    assert cppmetrics.function_name(node) == "get"
