"""Methods defined out of line, seen from the header that declares their
class (micro-step 0.7C3).

A class of a header gets the cyclomatic complexity of the methods that its
sources define out of line, and its fingerprint covers their bodies, so a
change in a source reaches the class in the header.
"""
import pytest

from uses_certifier import analyzers, certificate, certifier, config
from uses_certifier.analyzers import cppreverse
from uses_certifier.check import check
from uses_certifier.hashing import lines_digest
from uses_certifier.migration import Policy
from uses_certifier.signing import Signer

HEADER = """class Foo {
public:
    int a_;
    int get() const { return a_; }
    void bar();
    void baz();
    void write(int v);
};
"""

SOURCE = """#include "foo.hpp"

void Foo::bar() {
    if (a_) {
        a_ = 1;
    } else if (a_ > 1) {
        a_ = 2;
    }
}

void Foo::baz() {
    a_ = 0;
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

BROKEN_SOURCE = """#include "foo.hpp"

void Foo::bar() {
    int x = ;
}
"""

OVERLOADS = """#include "foo.hpp"

void Foo::write(int v) {
}

void Foo::write(int v, int w) {
    if (v) {
        v = w;
    }
}
"""

# Inline complexity 1 (get) plus the out-of-line ones: bar 3, baz 1.
WEIGHTED_WITH_SOURCE = 5
WEIGHTED_ALONE = 1


def _write(root, files):
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")


def _module(root, name):
    path = root / name
    return analyzers.analyze(path, path.read_text(encoding="utf-8"), name)


def _named(elements, qualname):
    (found,) = [e for e in elements if e.qualname == qualname]
    return found


def _header_classes(module):
    return {e.qualname: e for e in module.children if e.kind == "class"}


def _class_hashes(module):
    return {e.qualname: e.source_hash for e in module.walk()
            if e.kind == "class"}


def _changed(before, after):
    return {name for name in before if before[name] != after[name]}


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


def test_outofline_methods_list_their_complexity_in_line_order(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    methods = cppreverse.outofline_methods("Foo", tmp_path / "foo.hpp")
    assert [m.cyclomatic_complexity for m in methods] == [3, 1]
    assert [m.start_line for m in methods] == [3, 11]


def test_helper_outside_the_class_is_not_listed(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    assert len(cppreverse.outofline_methods("Foo", tmp_path / "foo.hpp")) == 2


def test_class_without_definitions_in_the_source_lists_nothing(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER + OTHER_CLASS,
                      "foo.cpp": OTHER_SOURCE})
    assert cppreverse.outofline_methods("Foo", tmp_path / "foo.hpp") == []


def test_header_class_adds_the_outofline_complexity(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    foo = _named(_module(tmp_path, "foo.hpp").children, "Foo")
    assert foo.metrics["weighted_complexity"] == WEIGHTED_WITH_SOURCE


def test_header_class_without_sources_is_unchanged(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER})
    foo = _named(_module(tmp_path, "foo.hpp").children, "Foo")
    assert foo.metrics["weighted_complexity"] == WEIGHTED_ALONE
    assert foo.source_hash == lines_digest(HEADER.splitlines())


def test_unparsable_source_is_ignored(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": BROKEN_SOURCE})
    assert cppreverse.outofline_methods("Foo", tmp_path / "foo.hpp") == []
    foo = _named(_module(tmp_path, "foo.hpp").children, "Foo")
    assert foo.metrics["weighted_complexity"] == WEIGHTED_ALONE


def test_unreadable_source_is_ignored(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER})
    (tmp_path / "foo.cpp").write_bytes(b"\xff\xfe void Foo::bar() {}")
    assert cppreverse.outofline_methods("Foo", tmp_path / "foo.hpp") == []


def test_overloads_are_both_counted(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": OVERLOADS})
    methods = cppreverse.outofline_methods("Foo", tmp_path / "foo.hpp")
    assert [m.cyclomatic_complexity for m in methods] == [1, 2]
    foo = _named(_module(tmp_path, "foo.hpp").children, "Foo")
    assert foo.metrics["weighted_complexity"] == WEIGHTED_ALONE + 3


def test_changed_body_in_the_source_changes_only_its_header_class(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER + OTHER_CLASS,
                      "foo.cpp": SOURCE + OTHER_SOURCE})
    before = _class_hashes(_module(tmp_path, "foo.hpp"))
    _write(tmp_path, {"foo.cpp": SOURCE.replace("a_ = 0;", "a_ = 9;")
                      + OTHER_SOURCE})
    after = _class_hashes(_module(tmp_path, "foo.hpp"))
    assert _changed(before, after) == {"Foo"}


def test_changed_other_class_in_the_source_changes_nothing_of_foo(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER + OTHER_CLASS,
                      "foo.cpp": SOURCE + OTHER_SOURCE})
    before = _class_hashes(_module(tmp_path, "foo.hpp"))
    _write(tmp_path, {"foo.cpp": SOURCE
                      + OTHER_SOURCE.replace("{\n}", "{\n    int x;\n}")})
    after = _class_hashes(_module(tmp_path, "foo.hpp"))
    assert _changed(before, after) == {"Other"}


def test_blank_line_after_the_methods_keeps_the_header_fingerprint(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    first = _class_hashes(_module(tmp_path, "foo.hpp"))
    _write(tmp_path, {"foo.cpp": SOURCE + "\n"})
    second = _class_hashes(_module(tmp_path, "foo.hpp"))
    assert first == second


@pytest.mark.parametrize("files", [
    {"foo.hpp": HEADER, "foo.cpp": SOURCE},
    {"foo.cpp": SOURCE, "foo.hpp": HEADER},
])
def test_certificate_is_valid_in_any_writing_order(project, rulebook, files):
    root = project(files)
    assert _check(_issue(root, rulebook)).ok


def test_changed_body_invalidates_the_header_class(project, rulebook):
    root = project({"foo.hpp": HEADER, "foo.cpp": SOURCE})
    path = _issue(root, rulebook)
    (root / "foo.cpp").write_text(SOURCE.replace("a_ = 0;", "a_ = 9;"))
    invalid = set(_check(path).invalid)
    assert {"foo.hpp:Foo", "foo.cpp:Foo::baz"} <= invalid
    assert "foo.hpp:foo.hpp" not in invalid


def test_changed_header_field_invalidates_the_source_methods(
        project, rulebook):
    root = project({"foo.hpp": HEADER, "foo.cpp": SOURCE})
    path = _issue(root, rulebook)
    (root / "foo.hpp").write_text(
        HEADER.replace("int a_;", "int a_;\n    int b_;"))
    invalid = set(_check(path).invalid)
    assert {"foo.cpp:Foo::bar", "foo.cpp:Foo::baz", "foo.hpp:Foo"} <= invalid
