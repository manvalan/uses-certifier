"""Identity of C++ overloads by their parameter types (micro-step 0.10).

A function whose qualified name is repeated in its file is named with its
parameter types: ``geo::Shape::write(int)``. A function with a unique name
keeps its qualname. Parameter names, default values and spaces do not take
part in the signature; ``const T&`` and ``T const&`` are the same type.
"""
from uses_certifier import certificate, certifier, config
from uses_certifier.check import check
from uses_certifier.migration import Policy
from uses_certifier.signing import Signer


def _module(tmp_path, text, name="foo.cpp"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return certifier.analyze_file(path, name)


def _functions(module):
    return [e for e in module.walk() if e.kind == "function"]


def _qualnames(tmp_path, text):
    return [f.qualname for f in _functions(_module(tmp_path, text))]


def _digests(module):
    return {f.qualname: f.source_hash for f in _functions(module)}


def test_overloads_are_named_by_their_parameter_types(tmp_path):
    text = ("namespace geo {\n"
            "void Shape::write(int value) { colour = value; }\n"
            "void Shape::write(const char* text) { (void)text; }\n"
            "}\n")
    assert _qualnames(tmp_path, text) == [
        "geo::Shape::write(int)", "geo::Shape::write(const char*)"]


def test_unique_name_keeps_its_qualname(tmp_path):
    assert _qualnames(tmp_path, "int f(int a) { return a; }\n") == ["f"]


def test_reordering_overloads_keeps_names_and_fingerprints(tmp_path):
    first = "void f(int a) { }\nvoid f(char c) { }\n"
    second = "void f(char c) { }\nvoid f(int a) { }\n"
    before = _digests(_module(tmp_path, first))
    after = _digests(_module(tmp_path, second))
    assert set(before) == {"f(int)", "f(char)"}
    assert before == after


def test_changing_one_overload_changes_only_its_fingerprint(tmp_path):
    first = "void f(int a) { }\nvoid f(char c) { }\n"
    second = "void f(int a) { a = 2; }\nvoid f(char c) { }\n"
    before = _digests(_module(tmp_path, first))
    after = _digests(_module(tmp_path, second))
    changed = {name for name in before if before[name] != after[name]}
    assert changed == {"f(int)"}


def test_const_reference_and_const_after_type_are_the_same(tmp_path):
    text = "void f(const T& a) { }\nvoid f(T const& b) { }\n"
    assert _qualnames(tmp_path, text) == ["f(const T&)", "f(const T&)#2"]


def test_parameter_names_and_defaults_are_ignored(tmp_path):
    text = "void f(int a = 1) { }\nvoid f(char) { }\n"
    assert _qualnames(tmp_path, text) == ["f(int)", "f(char)"]


def test_pointer_and_reference_markers_are_kept(tmp_path):
    text = "void f(int* p) { }\nvoid f(int& r) { }\nvoid f(int&& r) { }\n"
    assert _qualnames(tmp_path, text) == [
        "f(int*)", "f(int&)", "f(int&&)"]


def test_const_method_is_a_different_overload(tmp_path):
    text = ("class S {\n"
            "public:\n"
            "    int f() { return 1; }\n"
            "    int f() const { return 2; }\n"
            "};\n")
    assert _qualnames(tmp_path, text) == ["S::f()", "S::f() const"]


def test_identical_signatures_are_numbered_after_the_signature(tmp_path):
    text = ("#ifdef FAST\n"
            "void f(int a) { }\n"
            "#else\n"
            "void f(int a) { }\n"
            "#endif\n")
    assert _qualnames(tmp_path, text) == ["f(int)", "f(int)#2"]


def test_template_overload_is_distinct_from_concrete_one(tmp_path):
    text = ("template<class T> void f(T x) { }\n"
            "void f(int x) { }\n")
    assert _qualnames(tmp_path, text) == ["f(T)", "f(int)"]


def test_inline_class_methods_with_overloads(tmp_path):
    text = ("class Foo {\n"
            "public:\n"
            "    void write(int v) { }\n"
            "    void write(const char* t) { }\n"
            "};\n")
    assert _qualnames(tmp_path, text) == [
        "Foo::write(int)", "Foo::write(const char*)"]


def test_out_of_line_overloads_still_join_the_header_class(tmp_path):
    header = ("class Foo {\n"
              "public:\n"
              "    void write(int v);\n"
              "    void write(const char* t);\n"
              "};\n")
    source = ('#include "foo.hpp"\n'
              "void Foo::write(int v) { }\n"
              "void Foo::write(const char* t) { }\n")
    (tmp_path / "foo.hpp").write_text(header, encoding="utf-8")
    module = _module(tmp_path, source)
    (foo,) = [c for c in module.children if c.kind == "class"]
    assert foo.qualname == "Foo"
    assert [c.qualname for c in foo.children] == [
        "Foo::write(int)", "Foo::write(const char*)"]


OVERLOADS = "void f(int a) { }\nvoid f(char c) { }\n"


def _issue(root, rulebook):
    """Certify root and write its certificate inside it."""
    cert = certifier.certify(root, rulebook, config.ProjectConfig(),
                             Signer())
    path = root / config.CERTIFICATE
    path.parent.mkdir(exist_ok=True)
    certificate.write(cert, path)
    return path


def _check(path):
    data = certificate.read(path)
    root = certificate.sources_root(path, data)
    sources = certifier.discover(root, config.ProjectConfig())
    return check(data, sources, Signer(), Policy(""))


def test_reordering_overloads_invalidates_nothing(project, rulebook):
    root = project({"foo.cpp": OVERLOADS})
    path = _issue(root, rulebook)
    (root / "foo.cpp").write_text("void f(char c) { }\nvoid f(int a) { }\n")
    # The file entry hashes the whole text, so it changes; no overload does.
    assert set(_check(path).invalid) == {"foo.cpp:foo.cpp"}


def test_changing_one_overload_invalidates_only_its_entry(project, rulebook):
    root = project({"foo.cpp": OVERLOADS})
    path = _issue(root, rulebook)
    (root / "foo.cpp").write_text(
        "void f(int a) { a = 2; }\nvoid f(char c) { }\n")
    assert set(_check(path).invalid) == {"foo.cpp:f(int)", "foo.cpp:foo.cpp"}
