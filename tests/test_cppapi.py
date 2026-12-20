"""Tests for the swallowed_errors metric of C++ functions (micro-step 0.8).

A swallowed error is one of three things: a catch clause with an empty
body, an ESP-IDF call whose error-code result is discarded as a statement,
or the same call cast to void. Calls to ESP-IDF functions that return void
are not errors, so they are not counted. Lambdas and nested functions are
not walked.
"""
import pytest

from uses_certifier.analyzers import cppapi, cppsyntax, cppmetrics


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


def test_error_prefixes_and_void_functions_are_constants():
    from uses_certifier import constants

    assert constants.CPP_ERROR_PREFIXES == (
        "esp_", "nvs_", "gpio_", "i2c_", "spi_", "uart_", "i2s_")
    assert "esp_restart" in constants.CPP_VOID_ERROR_PREFIX_FUNCTIONS
    assert "esp_wifi_stop" not in constants.CPP_VOID_ERROR_PREFIX_FUNCTIONS
