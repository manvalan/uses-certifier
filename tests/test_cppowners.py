"""Out-of-line C++ methods grouped under the class declared in the header
(micro-step 0.7C2).

A function defined in a source file as ``Owner::name`` joins the class
``Owner`` declared in the header that pairs with the source. The class
element of the source measures only its length; each method also carries
the fingerprint of the declaration, so a change in the header reaches the
method in the source.
"""
from uses_certifier import analyzers, certificate, certifier, config
from uses_certifier.analyzers import cppowners
from uses_certifier.check import check
from uses_certifier.hashing import lines_digest
from uses_certifier.migration import Policy
from uses_certifier.signing import Signer

HEADER = """class Foo {
public:
    int a_;
    void bar();
    int baz();
};
"""

SOURCE = """#include "foo.hpp"

void Foo::bar() {
    a_ = 1;
}

int Foo::baz() {
    return a_;
}

int helper() {
    return 1;
}
"""

OTHER_CLASS = """class Other {
public:
    void run();
};
"""

OTHER_SOURCE = """
void Other::run() {
}
"""

BROKEN_HEADER = """class Foo {
public:
    void bar(
};
"""


def _write(root, files):
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")


def _module(root, name):
    path = root / name
    return analyzers.analyze(path, path.read_text(encoding="utf-8"), name)


def _named(module, qualname):
    (found,) = [e for e in module.walk() if e.qualname == qualname]
    return found


def _digests(module):
    return {e.qualname: e.source_hash for e in module.walk()
            if e.kind in ("function", "class")}


def _changed(before, after):
    return {name for name in before if before[name] != after[name]}


def test_out_of_line_methods_join_their_declared_class(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    module = _module(tmp_path, "foo.cpp")
    foo = _named(module, "Foo")
    assert foo.kind == "class"
    assert foo.synthetic is True
    assert [c.qualname for c in foo.children] == ["Foo::bar", "Foo::baz"]
    assert [c.qualname for c in module.children] == ["Foo", "helper"]


def test_class_element_of_a_source_measures_only_its_length(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    foo = _named(_module(tmp_path, "foo.cpp"), "Foo")
    assert foo.metrics == {"length_lines": 7}
    assert (foo.first_line, foo.start_line, foo.end_line) == (3, 3, 9)


def test_methods_keep_their_own_metrics(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    bar = _named(_module(tmp_path, "foo.cpp"), "Foo::bar")
    assert bar.metrics["cyclomatic_complexity"] == 1
    assert bar.metrics["parameter_count"] == 0


def test_without_header_methods_stay_under_the_module(tmp_path):
    _write(tmp_path, {"foo.cpp": SOURCE})
    module = _module(tmp_path, "foo.cpp")
    assert [c.qualname for c in module.children] == [
        "Foo::bar", "Foo::baz", "helper"]
    assert all(c.kind == "function" for c in module.children)


def test_header_with_parse_errors_is_ignored(tmp_path):
    _write(tmp_path, {"foo.hpp": BROKEN_HEADER, "foo.cpp": SOURCE})
    assert cppowners.header_classes(tmp_path / "foo.cpp") == {}
    module = _module(tmp_path, "foo.cpp")
    assert [c.qualname for c in module.children] == [
        "Foo::bar", "Foo::baz", "helper"]


def test_unreadable_header_is_ignored(tmp_path):
    (tmp_path / "foo.hpp").write_bytes(b"\xff\xfe class Foo {};")
    _write(tmp_path, {"foo.cpp": SOURCE})
    assert cppowners.header_classes(tmp_path / "foo.cpp") == {}


def test_header_classes_map_qualname_to_its_declaration(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    decls = cppowners.header_classes(tmp_path / "foo.cpp")
    assert set(decls) == {"Foo"}
    assert decls["Foo"].info.qualname == "Foo"
    assert decls["Foo"].digest == lines_digest(HEADER.splitlines())


def test_a_header_is_never_read_as_a_source(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER})
    assert cppowners.header_classes(tmp_path / "foo.hpp") == {}


def test_changed_header_field_changes_only_its_class_methods(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER + OTHER_CLASS,
                      "foo.cpp": SOURCE + OTHER_SOURCE})
    before = _digests(_module(tmp_path, "foo.cpp"))
    changed_header = HEADER.replace("int a_;", "int a_;\n    int b_;")
    _write(tmp_path, {"foo.hpp": changed_header + OTHER_CLASS})
    after = _digests(_module(tmp_path, "foo.cpp"))
    assert _changed(before, after) == {"Foo::bar", "Foo::baz", "Foo"}


def test_changed_field_of_another_class_changes_nothing_of_foo(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER + OTHER_CLASS,
                      "foo.cpp": SOURCE + OTHER_SOURCE})
    before = _digests(_module(tmp_path, "foo.cpp"))
    changed_other = OTHER_CLASS.replace(
        "void run();", "void run();\n    int x_;")
    _write(tmp_path, {"foo.hpp": HEADER + changed_other})
    after = _digests(_module(tmp_path, "foo.cpp"))
    assert _changed(before, after) == {"Other::run", "Other"}


def test_changed_body_changes_only_its_method_and_class(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER + OTHER_CLASS,
                      "foo.cpp": SOURCE + OTHER_SOURCE})
    before = _digests(_module(tmp_path, "foo.cpp"))
    _write(tmp_path, {"foo.cpp": SOURCE.replace("a_ = 1;", "a_ = 2;")
                      + OTHER_SOURCE})
    after = _digests(_module(tmp_path, "foo.cpp"))
    assert _changed(before, after) == {"Foo::bar", "Foo"}


def test_other_languages_are_not_affected_by_a_header(tmp_path):
    java = "class Foo {\n    void bar() {}\n}\n"
    _write(tmp_path, {"foo.hpp": HEADER, "foo.java": java})
    with_header = _digests(_module(tmp_path, "foo.java"))
    (tmp_path / "foo.hpp").unlink()
    assert _digests(_module(tmp_path, "foo.java")) == with_header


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


def test_certificate_is_valid_before_any_change(project, rulebook):
    root = project({"foo.hpp": HEADER, "foo.cpp": SOURCE})
    assert _check(_issue(root, rulebook)).ok


def test_changed_header_field_invalidates_the_out_of_line_method(
        project, rulebook):
    root = project({"foo.hpp": HEADER, "foo.cpp": SOURCE})
    path = _issue(root, rulebook)
    (root / "foo.hpp").write_text(
        HEADER.replace("int a_;", "int a_;\n    int b_;"))
    invalid = set(_check(path).invalid)
    assert {"foo.cpp:Foo::bar", "foo.cpp:Foo::baz"} <= invalid
    assert "foo.cpp:foo.cpp" not in invalid


def test_changed_body_invalidates_only_its_method_and_class(
        project, rulebook):
    root = project({"foo.hpp": HEADER, "foo.cpp": SOURCE})
    path = _issue(root, rulebook)
    (root / "foo.cpp").write_text(SOURCE.replace("a_ = 1;", "a_ = 2;"))
    assert set(_check(path).invalid) == {
        "foo.cpp:foo.cpp", "foo.cpp:Foo", "foo.cpp:Foo::bar", "foo.hpp:Foo"}
