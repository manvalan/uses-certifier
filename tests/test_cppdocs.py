"""Tests for the C++ documentation and visibility metrics (micro-step 0.6).

Documentation: a Doxygen comment right above a node (no blank line in
between), or a ``///<`` / ``//!<`` comment on the same line after it.
Visibility: a function of a header is public unless it sits under a
private or protected access specifier, is static at file or namespace
scope, or is inside an anonymous namespace. Definitions in source files
are never public for CC-003.
"""
from pathlib import Path

import pytest

from uses_certifier import analyzers
from uses_certifier.analyzers import cppdocs, cppmetrics, cppsyntax
from uses_certifier.evaluator import evaluate
from uses_certifier.model import Entity, Rule

DOC_CASES = [
    ("triple_slash", "/// doc\nvoid f() {}\n", True),
    ("block_star", "/** doc */\nvoid f() {}\n", True),
    ("bang_line", "//! doc\nvoid f() {}\n", True),
    ("bang_block", "/*! doc */\nvoid f() {}\n", True),
    ("blank_line_between", "/// doc\n\nvoid f() {}\n", False),
    ("plain_line_comment", "// plain\nvoid f() {}\n", False),
    ("plain_block_comment", "/* plain */\nvoid f() {}\n", False),
    ("empty_block_comment", "/**/\nvoid f() {}\n", False),
    ("nearest_comment_decides", "/// doc\n// plain\nvoid f() {}\n", False),
    ("doc_above_template",
     "/// doc\ntemplate<typename T>\nvoid f() {}\n", True),
    ("trailing_doc_of_previous_line",
     "int a; ///< doc\nvoid f() {}\n", False),
]


def _root(text):
    return cppsyntax.parse(text).root


def _first(text, node_type):
    root = _root(text)
    return next(n for n in cppsyntax.walk(root) if n.type == node_type)


def _doc_of(text, node_type):
    source = text.encode("utf-8")
    return cppdocs.has_doc_before(_first(text, node_type), source)


@pytest.mark.parametrize("text, expected", [
    (text, expected) for _, text, expected in DOC_CASES
], ids=[name for name, _, _ in DOC_CASES])
def test_has_doc_before_function(text, expected):
    assert _doc_of(text, "function_definition") is expected


def test_trailing_triple_slash_after_field_counts():
    text = "struct S {\n    int x; ///< the x coordinate\n};\n"
    assert _doc_of(text, "field_declaration") is True


def test_trailing_bang_after_field_counts():
    text = "struct S {\n    int x; //!< the x coordinate\n};\n"
    assert _doc_of(text, "field_declaration") is True


def test_field_without_comment_has_no_doc():
    text = "struct S {\n    int x;\n};\n"
    assert _doc_of(text, "field_declaration") is False


def _public_flags(text):
    root = _root(text)
    return [cppdocs.is_public_declaration(node)
            for node in cppmetrics.function_nodes(root)]


VISIBILITY_CASES = [
    ("private_method", "class A { private: void m() {} };", [False]),
    ("protected_method", "class A { protected: void m() {} };", [False]),
    ("public_method", "class A { public: void m() {} };", [True]),
    ("struct_default_public", "struct S { void m() {} };", [True]),
    ("class_default_private", "class A { void m() {} };", [False]),
    ("last_access_decides",
     "class A { public: void m() {} private: void p() {} };",
     [True, False]),
    ("free_function_in_header", "void f() {}", [True]),
    ("static_free_function_in_header", "static void f() {}", [False]),
    ("static_method_of_class",
     "class A { public: static void m() {} };", [True]),
    ("anonymous_namespace", "namespace { void f() {} }", [False]),
    ("named_namespace", "namespace n { void f() {} }", [True]),
    ("static_in_named_namespace",
     "namespace n { static void f() {} }", [False]),
    ("method_in_anonymous_namespace_class",
     "namespace { class A { public: void m() {} }; }", [False]),
]


@pytest.mark.parametrize("text, expected", [
    (text, expected) for _, text, expected in VISIBILITY_CASES
], ids=[name for name, _, _ in VISIBILITY_CASES])
def test_is_public_declaration(text, expected):
    assert _public_flags(text) == expected


def test_is_header_by_suffix():
    for name in ("shapes.h", "shapes.hpp", "shapes.hh", "shapes.hxx"):
        assert cppdocs.is_header(name) is True, name
    for name in ("shapes.cpp", "shapes.cc", "shapes.cxx", "shapes.c"):
        assert cppdocs.is_header(name) is False, name


def _cpp_function_metrics(name, text):
    module = analyzers.analyze(Path(name), text, name)
    return {f.name: f.metrics for f in module.walk()
            if f.kind == "function"}


INLINE_HEADER = (
    "/** @brief Documented. */\n"
    "inline int documented() { return 1; }\n"
    "\n"
    "inline int bare() { return 2; }\n"
)


def test_header_metrics_document_and_visibility():
    metrics = _cpp_function_metrics("sample.hpp", INLINE_HEADER)
    assert metrics["documented"]["has_docstring"] is True
    assert metrics["documented"]["is_public"] is True
    assert metrics["bare"]["has_docstring"] is False
    assert metrics["bare"]["is_public"] is True


def test_source_file_definitions_are_never_public():
    metrics = _cpp_function_metrics("sample.cpp", INLINE_HEADER)
    assert metrics["documented"]["has_docstring"] is True
    assert metrics["documented"]["is_public"] is False
    assert metrics["bare"]["is_public"] is False


def test_cc003_flags_undocumented_public_header_function_only():
    cc003 = Rule(
        id="CC-003", name="public-function-docstring",
        title="Public functions have a docstring", scope="function",
        metric="has_docstring", operator="==", threshold=True,
        severity="info", applies_to="public",
    )
    for name, flagged in (("sample.hpp", {"bare"}), ("sample.cpp", set())):
        path = Path(name)
        module = analyzers.analyze(path, INLINE_HEADER, name)
        evaluate(module, [cc003])
        found = {f.name for f in module.walk()
                 if f.kind == "function" and f.violations}
        assert found == flagged, name


def _entity(name, metrics=None):
    return Entity(
        kind="function", name=name, qualname=name, language="cpp",
        path="x.hpp", first_line=1, start_line=1, end_line=1,
        source_hash="", metrics=metrics or {},
    )


@pytest.mark.parametrize("name, metrics, expected", [
    ("plain", {}, True),
    ("_private", {}, False),
    ("_hidden_by_metric", {"is_public": True}, True),
    ("visible_by_metric", {"is_public": False}, False),
])
def test_entity_is_public_uses_metric_then_name(name, metrics, expected):
    assert _entity(name, metrics).is_public is expected
