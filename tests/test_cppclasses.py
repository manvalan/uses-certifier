"""Tests for the C++ class reader (micro-step 0.7A).

Classes are read from the tree: every class or struct with a body, nested
ones included. A field is a non-static data declarator; a method is a
function declaration or definition, a defaulted or deleted one included.
"""
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from uses_certifier.analyzers import cppclasses, cppsyntax

SHAPES = Path(__file__).parent / "fixtures" / "cpp" / "shapes.hpp"


def _classes(text):
    root = cppsyntax.parse(text).root
    return cppclasses.classes(root, text.encode("utf-8"))


def _only(text):
    found = _classes(text)
    assert len(found) == 1
    return found[0]


def test_empty_class_has_no_members():
    info = _only("class A {};")
    assert info.qualname == "A"
    assert info.field_count == 0
    assert info.declared_method_count == 0
    assert info.undocumented_public_members == 0


@pytest.mark.parametrize("text, expected", [
    ("struct S { int x; int y; };", 2),
    ("struct S { int a, b; };", 2),
    ("struct S { static constexpr int K = 1; };", 0),
    ("struct S { static const int K = 2; };", 0),
    ("struct S { const int x; };", 1),
    ("struct S { constexpr int x = 3; };", 1),
])
def test_field_count(text, expected):
    assert _only(text).field_count == expected


FIELD_NAME_CASES = [
    ("struct S { int x; int y; };", {"x", "y"}),
    ("struct S { int a, b; };", {"a", "b"}),
    ("struct S { static constexpr int K = 1; };", set()),
    ("struct S { static const int K = 2; };", set()),
    ("struct S { const int x; };", {"x"}),
    ("struct S { constexpr int x = 3; };", {"x"}),
    ("struct S { char* name_; };", {"name_"}),
    ("struct S { int buf_[4]; };", {"buf_"}),
    ("struct S { int& ref_; };", {"ref_"}),
    ("struct S { int *a, b; };", {"a", "b"}),
    ("struct S { void f(); int x; };", {"x"}),
]


def _names_of(text):
    info = _only(text)
    return cppclasses.field_names(info.node, text.encode("utf-8"))


@pytest.mark.parametrize("text, expected", FIELD_NAME_CASES)
def test_field_names(text, expected):
    assert _names_of(text) == frozenset(expected)


@pytest.mark.parametrize("text", [text for text, _ in FIELD_NAME_CASES])
def test_field_names_count_as_field_count(text):
    info = _only(text)
    names = cppclasses.field_names(info.node, text.encode("utf-8"))
    assert len(names) == info.field_count


def test_field_names_of_shapes_fixture_match_field_count():
    text = SHAPES.read_text(encoding="utf-8")
    shape, point = _classes(text)
    source = text.encode("utf-8")
    assert cppclasses.field_names(shape.node, source) == {
        "width", "height", "colour"}
    assert len(cppclasses.field_names(point.node, source)) == (
        point.field_count)


def test_declared_methods_are_counted_in_all_forms():
    text = ("class A { public: void f(); int g() const; A(); ~A();"
            " void h() {} void d() = default; A(const A&) = delete; };")
    assert _only(text).declared_method_count == 7


def test_pointer_and_reference_methods_are_methods():
    info = _only("struct S { int* p(); int& r(); };")
    assert info.declared_method_count == 2
    assert info.field_count == 0


def test_template_method_is_a_method():
    info = _only("struct S { template<typename U> void t(U u); };")
    assert info.declared_method_count == 1


def test_forward_declarations_are_ignored():
    assert _classes("class Foo; struct Bar;") == []


def test_nested_classes_get_scoped_qualnames():
    text = ("namespace geo { class Shape { int a; };"
            " struct Outer { struct Inner { int b; }; }; }")
    names = [info.qualname for info in _classes(text)]
    assert names == ["geo::Shape", "geo::Outer", "geo::Outer::Inner"]


def test_class_default_access_is_private():
    assert _only("class A { int x; };").undocumented_public_members == 0


def test_struct_default_access_is_public():
    assert _only("struct S { int x; };").undocumented_public_members == 1


def test_trailing_doc_on_field_documents_it():
    text = "struct S { int x; ///< the x\n};"
    assert _only(text).undocumented_public_members == 0


def test_only_undocumented_public_members_are_counted():
    text = "struct S { int x; ///< doc\n int y; };"
    assert _only(text).undocumented_public_members == 1


def test_template_class_doc_above_template_counts():
    text = "/// doc\ntemplate<typename T>\nclass Box { T v; };"
    info = _only(text)
    assert info.has_docstring is True
    assert info.field_count == 1


def test_class_without_doc_has_no_docstring():
    assert _only("class Box {};").has_docstring is False


def test_doc_block_above_struct_counts():
    assert _only("/** doc */\nstruct S { int x; };").has_docstring is True


def test_class_in_anonymous_namespace_is_not_public():
    info = _only("namespace { class A { int x; }; }")
    assert info.is_public is False
    assert info.undocumented_public_members == 0


def test_class_in_named_namespace_is_public():
    assert _only("namespace n { class A {}; }").is_public is True


def test_class_info_is_frozen():
    info = _only("class A {};")
    with pytest.raises(FrozenInstanceError):
        info.field_count = 5


def test_shapes_fixture_values():
    text = SHAPES.read_text(encoding="utf-8")
    shape, point = _classes(text)
    assert shape.qualname == "geo::Shape"
    assert shape.field_count == 3
    assert shape.declared_method_count == 2
    assert shape.undocumented_public_members == 3
    assert shape.has_docstring is True
    assert point.qualname == "geo::Point"
    assert point.field_count == 2
    assert point.declared_method_count == 0
    assert point.undocumented_public_members == 2
    assert point.has_docstring is False
