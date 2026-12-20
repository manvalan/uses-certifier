"""Tests for the tree-sitter C++ syntax adapter."""
from pathlib import Path

import pytest

from uses_certifier.analyzers import cppsyntax

FIXTURES = Path(__file__).parent / "fixtures" / "cpp"

VALID_SNIPPETS = {
    "class": "class A { public: int x; void f(); };",
    "function": "int add(int a, int b) { return a + b; }",
    "extern_c": 'extern "C" void app_main(void) {}',
    "esp_macro_call": "void run(int x) { ESP_ERROR_CHECK(x); }",
    "template": "template <typename T> T id(T v) { return v; }",
    "lambda": "auto f = [](int a) { return a + 1; };",
}


def test_valid_snippets_have_no_errors():
    for name, text in VALID_SNIPPETS.items():
        assert cppsyntax.parse_error_count(text) == 0, name


def test_iram_attr_macro_has_no_errors():
    assert cppsyntax.parse_error_count("void IRAM_ATTR isr(void) {}") == 0


ATTRIBUTE_POSITION_SNIPPETS = [
    "void IRAM_ATTR f(void) {}",
    "static int DRAM_ATTR x = 1;",
    "static int RTC_DATA_ATTR y = 2;",
    "static int RTC_NOINIT_ATTR z;",
    "static int EXT_RAM_BSS_ATTR w;",
    "NOINLINE_ATTR void g(void) {}",
    "FORCE_INLINE_ATTR void h(void) {}",
]


@pytest.mark.parametrize("text", ATTRIBUTE_POSITION_SNIPPETS)
def test_every_esp_idf_attribute_macro_is_accepted(text):
    assert cppsyntax.parse_error_count(text) == 0, text


def test_unknown_macro_in_attribute_position_still_fails():
    assert cppsyntax.parse_error_count("void MY_UNKNOWN_ATTR f(void) {}") > 0


def test_attribute_macro_keeps_error_line_numbers():
    text = "void IRAM_ATTR f(void) {}\n\nint a = ;\n"
    lines = [line for line, _ in cppsyntax.parse(text).errors]
    assert lines == [3]


def test_broken_code_reports_errors():
    assert cppsyntax.parse_error_count("int f( { ;;") > 0


def test_error_is_reported_on_its_line():
    text = "void f() {\n  int a = ;\n}\n"
    syntax = cppsyntax.parse(text)
    lines = [line for line, _ in syntax.errors]
    assert lines == [2]


def test_error_entries_are_line_and_short_text():
    syntax = cppsyntax.parse("int f( { ;;")
    line, label = syntax.errors[0]
    assert line == 1
    assert isinstance(label, str) and label


def test_walk_visits_function_and_class_definitions():
    text = "class Box { int w; };\nint area() { return 1; }\n"
    root = cppsyntax.parse(text).root
    kinds = {node.type for node in cppsyntax.walk(root)}
    assert "class_specifier" in kinds
    assert "function_definition" in kinds


def test_walk_yields_the_node_itself_first():
    root = cppsyntax.parse("int x;").root
    assert next(cppsyntax.walk(root)) == root


def test_node_text_returns_source_slice():
    text = "int add(int a) { return a; }"
    syntax = cppsyntax.parse(text)
    source = text.encode("utf-8")
    functions = [
        node for node in cppsyntax.walk(syntax.root)
        if node.type == "function_definition"
    ]
    assert len(functions) == 1
    assert cppsyntax.node_text(functions[0], source) == text


def test_shapes_fixtures_have_no_errors():
    for name in ("shapes.cpp", "shapes.hpp"):
        text = (FIXTURES / name).read_text(encoding="utf-8")
        assert cppsyntax.parse_error_count(text) == 0, name
