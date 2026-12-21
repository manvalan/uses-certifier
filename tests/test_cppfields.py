"""Data members as activated objects of C++ functions (micro-step 0.7D).

A function uses a field bare (``a_``, not ``this->a_``): the field counts
when its class is known, that is, when the function is inline in the class
or defined out of line in a source whose paired header declares the class.
A parameter or a local with the same name hides the field and does not
count twice.
"""
from uses_certifier import analyzers

HEADER = "class Foo {\npublic:\n    int a_;\n    int get();\n};\n"
SOURCE = '#include "foo.hpp"\n\nint Foo::get() {\n    return a_ + 1;\n}\n'


def _write(root, files):
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")


def _activated(root, name):
    """activated_objects of each function of a file, in walk order."""
    path = root / name
    module = analyzers.analyze(path, path.read_text(encoding="utf-8"), name)
    return [f.metrics["activated_objects"] for f in module.walk()
            if f.kind == "function"]


def test_out_of_line_method_uses_header_field(tmp_path):
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": SOURCE})
    assert _activated(tmp_path, "foo.cpp") == [1]


def test_out_of_line_method_without_header_sees_no_field(tmp_path):
    _write(tmp_path, {"foo.cpp": SOURCE})
    assert _activated(tmp_path, "foo.cpp") == [0]


def test_inline_method_uses_bare_field_of_its_class(tmp_path):
    text = "class Foo {\npublic:\n    int a_;\n    int get() {\n" \
           "        return a_ + 1;\n    }\n};\n"
    _write(tmp_path, {"foo.hpp": text})
    assert _activated(tmp_path, "foo.hpp") == [1]


def test_parameter_hiding_the_field_counts_once(tmp_path):
    source = ('#include "foo.hpp"\n\nint Foo::get(int a_) {\n'
              "    return a_;\n}\n")
    _write(tmp_path, {"foo.hpp": HEADER, "foo.cpp": source})
    assert _activated(tmp_path, "foo.cpp") == [1]
