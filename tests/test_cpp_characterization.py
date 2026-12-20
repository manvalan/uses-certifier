"""Characterization tests for the C++ analysis (micro-step 0.1).

The values asserted here are FROZEN: they are what uses-certifier produces
today for the fixtures in tests/fixtures/cpp (shapes.hpp, shapes.cpp).
They are not a statement that the values are correct. A change that moves
any of them makes a test fail, so the change is visible; update a value
only after deciding that the new behaviour is intended.

Nesting depth (``max_nesting``) is measured on the tree-sitter tree, see
test_cppmetrics.py; Shape::scale nests for > if > if and gives 3.

Known limits observed on these fixtures. Each one has a test that asserts
the current behaviour, marked with a "LIMITE NOTO" comment:

- class fields are not visible: no ``field_count`` metric on the class and
  no element for the fields;
- a class declared only in a header is not seen: ``geo::Shape`` is declared
  in shapes.hpp, but only the definitions in shapes.cpp create its element,
  and the declared-only methods are not elements of shapes.hpp;
- a namespace is reported as a synthetic class (``geo``), because the
  qualified name is split on ``::``;
- overloads keep the same qualname in ``analyze()``: both
  ``Shape::write`` entries are ``geo::Shape::write``; the ``#2`` suffix is
  added afterwards by ``certifier._number_duplicate_names``;
- global variables are not elements, and macro calls such as
  ``ESP_ERROR_CHECK`` are not expanded nor counted as branches.
"""
from pathlib import Path

from uses_certifier import analyzers, certifier

FIXTURES = Path(__file__).parent / "fixtures" / "cpp"

FUNCTION_KEYS = {
    "cyclomatic_complexity", "parameter_count", "length_lines",
    "max_line_width", "return_count", "boolean_parameters",
    "generic_name", "swallowed_errors", "magic_numbers", "max_nesting",
    "activated_objects", "has_docstring", "is_public",
}
MODULE_KEYS = {"length_lines", "magic_numbers", "max_line_width",
               "todo_count"}
CLASS_KEYS = {"method_count", "weighted_complexity", "length_lines"}

# (qualname, cyclomatic_complexity, parameter_count, length_lines,
#  max_line_width), in walk order; the two Shape::write are kept apart
# by position.
CPP_FUNCTIONS = [
    ("app_main", 1, 0, 1, 33),
    ("geo::Shape::area", 1, 0, 3, 26),
    ("geo::Shape::scale", 4, 1, 9, 38),
    ("geo::Shape::write", 1, 1, 3, 30),
    ("geo::Shape::write", 1, 1, 3, 37),
    ("geo::is_valid", 2, 1, 6, 28),
    ("geo::configure_pin", 1, 0, 4, 32),
]


def _analyze(name):
    """Module element of a fixture, analysed under its own file name."""
    path = FIXTURES / name
    return analyzers.analyze(path, path.read_text(encoding="utf-8"), name)


def _functions(module):
    return [e for e in module.walk() if e.kind == "function"]


def _classes(module):
    return [e for e in module.walk() if e.kind == "class"]


def test_cpp_source_tree():
    module = _analyze("shapes.cpp")
    assert [(e.kind, e.qualname) for e in module.walk()] == [
        ("module", "shapes.cpp"),
        ("function", "app_main"),
        ("class", "geo::Shape"),
        ("function", "geo::Shape::area"),
        ("function", "geo::Shape::scale"),
        ("function", "geo::Shape::write"),
        ("function", "geo::Shape::write"),
        ("class", "geo"),
        ("function", "geo::is_valid"),
        ("function", "geo::configure_pin"),
    ]


def test_cpp_header_tree():
    module = _analyze("shapes.hpp")
    assert [(e.kind, e.qualname) for e in module.walk()] == [
        ("module", "shapes.hpp"),
        ("class", "geo"),
        ("function", "geo::manhattan"),
    ]


def test_cpp_function_metrics():
    functions = _functions(_analyze("shapes.cpp"))
    actual = [
        (f.qualname, f.metrics["cyclomatic_complexity"],
         f.metrics["parameter_count"], f.metrics["length_lines"],
         f.metrics["max_line_width"])
        for f in functions
    ]
    assert actual == CPP_FUNCTIONS


def test_cpp_function_metric_keys_and_defaults():
    for function in _functions(_analyze("shapes.cpp")):
        assert set(function.metrics) == FUNCTION_KEYS, function.qualname
        assert function.metrics["magic_numbers"] == 0
        assert function.metrics["generic_name"] is False
        assert function.metrics["swallowed_errors"] == 0
        # Definitions in a source file are never public (micro-step 0.6).
        assert function.metrics["is_public"] is False
        assert function.metrics["has_docstring"] is False


def test_cpp_header_function_metrics():
    (manhattan,) = _functions(_analyze("shapes.hpp"))
    assert set(manhattan.metrics) == FUNCTION_KEYS
    # Inline in the named namespace geo, with no comment above it.
    assert manhattan.metrics["has_docstring"] is False
    assert manhattan.metrics["is_public"] is True
    assert manhattan.metrics["cyclomatic_complexity"] == 1
    assert manhattan.metrics["parameter_count"] == 2
    assert manhattan.metrics["length_lines"] == 3
    assert manhattan.metrics["max_line_width"] == 54


def test_cpp_synthetic_class_metrics():
    classes = _classes(_analyze("shapes.cpp"))
    actual = [(c.qualname, c.synthetic, c.metrics) for c in classes]
    assert actual == [
        ("geo::Shape", True, {"method_count": 4,
                              "weighted_complexity": 7,
                              "length_lines": 21}),
        ("geo", True, {"method_count": 2,
                       "weighted_complexity": 3,
                       "length_lines": 11}),
    ]
    for cls in classes:
        assert set(cls.metrics) == CLASS_KEYS, cls.qualname


def test_cpp_header_class_metrics():
    (geo,) = _classes(_analyze("shapes.hpp"))
    assert geo.synthetic is True
    assert geo.metrics == {"method_count": 1,
                           "weighted_complexity": 1,
                           "length_lines": 3}


def test_cpp_module_metrics():
    expected = {
        "shapes.cpp": {"length_lines": 43, "max_line_width": 38,
                       "todo_count": 0, "magic_numbers": 0},
        "shapes.hpp": {"length_lines": 32, "max_line_width": 60,
                       "todo_count": 0, "magic_numbers": 0},
    }
    for name, metrics in expected.items():
        module = _analyze(name)
        assert set(module.metrics) == MODULE_KEYS, name
        assert module.metrics == metrics, name


def test_cpp_nesting_is_measured_on_the_syntax_tree():
    # Shape::scale annida for > if > if: profondita' 3. La misura viene
    # dall'albero tree-sitter (cppmetrics), non da lizard.
    (scale,) = [f for f in _functions(_analyze("shapes.cpp"))
                if f.qualname == "geo::Shape::scale"]
    assert scale.metrics["max_nesting"] == 3
    assert scale.metrics["cyclomatic_complexity"] == 4


def test_limit_class_fields_are_not_visible():
    # LIMITE NOTO: i campi della classe non sono visibili: nessuna
    # field_count e nessun elemento per i campi (width, height, colour).
    shape = _classes(_analyze("shapes.cpp"))[0]
    assert shape.qualname == "geo::Shape"
    assert "field_count" not in shape.metrics
    assert shape.children and all(
        c.kind == "function" for c in shape.children)


def test_limit_class_declared_only_in_header_is_not_seen():
    # LIMITE NOTO: geo::Shape e' dichiarata in shapes.hpp ma non ha un
    # elemento li': la classe nasce solo dalle definizioni in shapes.cpp;
    # area e scale, dichiarate senza corpo, non sono elementi dell'header.
    module = _analyze("shapes.hpp")
    qualnames = {e.qualname for e in module.walk()}
    assert "geo::Shape" not in qualnames
    assert "geo::Shape::area" not in qualnames
    assert "geo::Shape::scale" not in qualnames


def test_limit_namespace_is_reported_as_a_class():
    # LIMITE NOTO: il namespace geo diventa una classe sintetica, perche'
    # il nome qualificato viene spezzato su "::".
    classes = {c.qualname: c for c in _classes(_analyze("shapes.cpp"))}
    assert classes["geo"].synthetic is True
    assert classes["geo"].metrics["method_count"] == 2


def test_limit_overloads_share_one_qualname_in_analyze():
    # LIMITE NOTO: i due Shape::write hanno lo stesso qualname in
    # analyze(); non compare alcun suffisso tipo "#2".
    writes = [f for f in _functions(_analyze("shapes.cpp"))
              if f.name == "write"]
    assert [w.qualname for w in writes] == ["geo::Shape::write"] * 2
    assert [w.start_line for w in writes] == [21, 25]
    assert all("#" not in w.qualname for w in writes)


def test_overload_suffix_is_added_by_certifier():
    # Il suffisso "#2" nasce in certifier._number_duplicate_names, non in
    # analyze(): questo test ne documenta il risultato attuale.
    module = _analyze("shapes.cpp")
    certifier._number_duplicate_names(module)
    names = [f.qualname for f in _functions(module) if f.name == "write"]
    assert names == ["geo::Shape::write", "geo::Shape::write#2"]


def test_limit_global_variable_and_macro_are_not_elements():
    # LIMITE NOTO: la variabile globale g_counter non e' un elemento; le
    # macro (ESP_ERROR_CHECK, gpio_set_level) non sono espanse e
    # ESP_ERROR_CHECK non conta come ramo: configure_pin resta a 1.
    module = _analyze("shapes.cpp")
    assert {e.kind for e in module.walk()} == {"module", "class",
                                                "function"}
    assert all("g_counter" not in e.qualname for e in module.walk())
    (configure_pin,) = [f for f in _functions(module)
                        if f.name == "configure_pin"]
    assert configure_pin.metrics["cyclomatic_complexity"] == 1
