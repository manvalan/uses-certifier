"""Class elements of C++ modules, read on the syntax tree (micro-step 0.7C1).

Each class or struct with a body is an element of kind "class"; the
functions defined inline in its body are its children. A class nested in
another class is a module child of its own, as the qualified name shows.
"""
from uses_certifier import analyzers
from uses_certifier.analyzers import cppsyntax

COUNTER = """class Counter {
public:
    int value() const { return count; }
    void reset() { count = 0; }
    int count;
};
"""

NESTED = """class Outer {
public:
    void outer_work() {}
    class Inner {
    public:
        void inner_work() {}
    };
};
"""

WEIGHTED = """class Gate {
public:
    int open(int a) { if (a) { return 1; } return 0; }
    int close() { return 0; }
};
"""

DECLARED_ONLY = """class Port {
public:
    int read();
    void write(int value);
};
"""

BOX = """template <typename T>
class Box {
public:
    T get() { return value_; }
    T value_;
};
"""

BROKEN = """class Broken {
public:
    void run() {
        int x = ;
    }
};
void helper() {}
"""


def _module(text, name="unit.hpp"):
    return analyzers.analyze(name, text, name)


def _classes(module):
    return [e for e in module.walk() if e.kind == "class"]


def _named(elements, qualname):
    (found,) = [e for e in elements if e.qualname == qualname]
    return found


def test_inline_functions_are_children_of_their_class():
    cls = _named(_module(COUNTER).children, "Counter")
    assert cls.kind == "class"
    assert cls.synthetic is False
    assert [c.qualname for c in cls.children] == [
        "Counter::value", "Counter::reset"]
    assert all(c.kind == "function" for c in cls.children)


def test_class_metrics_count_fields_and_methods():
    cls = _named(_module(COUNTER).children, "Counter")
    assert cls.metrics["field_count"] == 1
    assert cls.metrics["method_count"] == 2
    assert cls.metrics["length_lines"] == 6


def test_nested_class_function_goes_to_the_innermost_class():
    module = _module(NESTED)
    outer = _named(module.children, "Outer")
    inner = _named(module.children, "Outer::Inner")
    assert [c.qualname for c in outer.children] == ["Outer::outer_work"]
    assert [c.qualname for c in inner.children] == [
        "Outer::Inner::inner_work"]
    assert {c.qualname for c in _classes(module)} == {
        "Outer", "Outer::Inner"}


def test_weighted_complexity_sums_the_complexity_of_inline_functions():
    cls = _named(_module(WEIGHTED).children, "Gate")
    complexities = [c.metrics["cyclomatic_complexity"]
                    for c in cls.children]
    assert complexities == [2, 1]
    assert cls.metrics["weighted_complexity"] == sum(complexities) == 3


def test_declared_only_class_has_no_children():
    cls = _named(_module(DECLARED_ONLY).children, "Port")
    assert cls.children == []
    assert cls.metrics["method_count"] == 2
    assert cls.metrics["weighted_complexity"] == 0


def test_template_class_starts_on_the_template_line():
    cls = _named(_module(BOX).children, "Box")
    assert cls.first_line == cls.start_line == 1
    assert cls.end_line == 6
    assert cls.metrics["field_count"] == 1
    assert [c.qualname for c in cls.children] == ["Box::get"]


def test_syntax_error_keeps_every_function_flat_under_the_module():
    assert cppsyntax.parse(BROKEN).errors
    module = _module(BROKEN)
    assert _classes(module) == []
    assert all(child.kind == "function" for child in module.children)
    assert {child.name for child in module.children} == {"run", "helper"}
    assert module.metrics["parse_errors"] > 0
