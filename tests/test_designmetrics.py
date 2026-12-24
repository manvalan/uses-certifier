"""Design metrics of Python functions (book practices 13.1.3, 7.2.4,
7.2.3 and 4.2.2)."""
import textwrap

import pytest

from uses_certifier import certifier
from uses_certifier.analyzers import (cppdesign, cppmetrics, cppsyntax,
                                     designmetrics, python)


def _metrics(source, name):
    """Metrics of the element called name in a Python source."""
    module = python.analyze(textwrap.dedent(source), "tests/test_a.py")
    return next(e for e in module.walk() if e.qualname == name).metrics


@pytest.mark.parametrize("call", [
    "time.time()", "datetime.now()", "datetime.datetime.utcnow()",
    "date.today()", "random.choice(xs)", "secrets.token_hex()",
    "uuid.uuid4()", "uuid4()", "os.urandom(xs)", "input()",
])
def test_query_reading_a_nondeterministic_source(call):
    source = f"def pick(xs):\n    seed = {call}\n    return seed\n"

    metrics = _metrics(source, "pick")

    assert metrics["nondeterministic_queries"] == 1


@pytest.mark.parametrize("source", [
    "def log(xs):\n    xs.append(time.time())\n",
    "def now():\n    return datetime.now()\n",
    "def total(xs):\n    seed = sorted(xs)\n    return seed\n",
    "def stamp(xs):\n    value = xs.time()\n    return value\n",
])
def test_commands_adapters_and_pure_queries_are_not_counted(source):
    name = source.split("(")[0].split()[-1]

    metrics = _metrics(source, name)

    assert metrics["nondeterministic_queries"] == 0


@pytest.mark.parametrize("source", [
    "def is_valid(x) -> bool:\n    return check(x)\n",
    "def validate_email(x):\n    return '@' in x\n",
    "def isValidDate(x):\n    if x:\n        return True\n    return False\n",
    "def has_valid_name(x):\n    return not x\n",
    "def validator(x):\n    return isinstance(x, str)\n",
])
def test_validator_returning_a_bool(source):
    name = source.split("(")[0].split()[-1]

    metrics = _metrics(source, name)

    assert metrics["boolean_validator"] is True


@pytest.mark.parametrize("source", [
    "def parse_email(x) -> bool:\n    return '@' in x\n",
    "def validate(x):\n    return Email(x)\n",
    "def validate(x):\n    if not x:\n        raise ValueError(x)\n",
    "def validity(x):\n    return x > 0\n",
])
def test_parsers_and_other_names_are_not_validators(source):
    name = source.split("(")[0].split()[-1]

    metrics = _metrics(source, name)

    assert metrics["boolean_validator"] is False


ENVIOUS = """\
class Invoice:
    def total(self, order):
        return order.price * order.quantity - order.discount + self.fee
"""


def test_method_using_another_objects_features():
    metrics = _metrics(ENVIOUS, "Invoice.total")

    assert metrics["feature_envy"] is True


@pytest.mark.parametrize("source", [
    ENVIOUS.replace("self.fee", "self.fee + self.tax + self.rate"
                    " + self.base"),
    ENVIOUS.replace("order.discount", "self.discount"),
    ENVIOUS.replace("self, order", "cls, order"),
    "def total(order):\n    return order.a + order.b + order.c\n",
])
def test_methods_that_use_their_own_object_are_not_envious(source):
    name = "total" if source.startswith("def") else "Invoice.total"

    metrics = _metrics(source, name)

    assert metrics["feature_envy"] is False


AAA = '''\
def test_total():
    """Docstring."""
    order = Order(2)

    total = order.total()

    assert total == 2
'''


def test_test_with_three_phases():
    metrics = _metrics(AAA, "test_total")

    assert metrics["test_phase_count"] == 3


@pytest.mark.parametrize("source, phases", [
    (AAA.replace("\n\n", "\n"), 1),
    (AAA + "\n    assert order\n", 4),
    (AAA.replace("\n\n", "\n\n\n", 1), 3),
    (AAA.replace("order = Order(2)", 'text = """a\n\nb"""'), 3),
])
def test_phases_are_counted_on_blank_lines_outside_strings(source,
                                                           phases):
    metrics = _metrics(source, "test_total")

    assert metrics["test_phase_count"] == phases


def test_functions_that_are_not_tests_have_no_phase_count():
    metrics = _metrics(AAA.replace("test_total", "total"), "total")

    assert "test_phase_count" not in metrics


def _cpp(source):
    """The single function definition node of a C++ source."""
    root = cppsyntax.parse(source).root
    (node,) = cppmetrics.function_nodes(root)
    return node


@pytest.mark.parametrize("body", [
    "auto t = std::chrono::system_clock::now(); return t.x;",
    "auto t = steady_clock::now(); return t;",
    "int r = rand(); return r;",
    "std::random_device device; return device();",
    "uint32_t r = esp_random(); return r;",
    "int64_t t = esp_timer_get_time(); return t;",
])
def test_cpp_query_reading_a_nondeterministic_source(body):
    node = _cpp(f"int pick() {{ {body} }}")

    count = cppdesign.nondeterministic_queries(node)

    assert count == 1


@pytest.mark.parametrize("source", [
    "void log() { push(esp_timer_get_time()); }",
    "int64_t now() { return esp_timer_get_time(); }",
    "int total(int a) { int b = random_offset(a); return b; }",
    "esp_err_t start() { int t = time(nullptr); return run(t); }",
])
def test_cpp_commands_adapters_and_pure_queries_are_not_counted(source):
    node = _cpp(source)

    count = cppdesign.nondeterministic_queries(node)

    assert count == 0


@pytest.mark.parametrize("source, expected", [
    ("bool isValid(int x) { return x > 0; }", True),
    ("bool Date::validate(int x) { return x > 0; }", True),
    ("bool is_valid_name(const char *x) { return x; }", True),
    ("Email parseEmail(const char *x) { return Email(x); }", False),
    ("int validate(int x) { return x; }", False),
    ("bool isOpen() { return open_; }", False),
])
def test_cpp_validator_returning_bool(source, expected):
    node = _cpp(source)

    found = cppdesign.is_boolean_validator(node)

    assert found is expected


def test_cpp_functions_get_the_design_metrics(project):
    root = project({"a.cpp": "bool isValid(int x) { return x > 0; }\n"})

    module = certifier.analyze_file(root / "a.cpp", "a.cpp")

    (function,) = module.children
    assert function.metrics["boolean_validator"] is True
    assert function.metrics["nondeterministic_queries"] == 0


@pytest.mark.parametrize("relpath, expected", [
    ("tests/test_orders.py", True), ("test_orders.py", True),
    ("src/orders_test.py", True), ("src/test/orders.py", True),
    ("src/orders.py", False), ("src/testing.py", False),
])
def test_test_files(relpath, expected):
    found = designmetrics.is_test_file(relpath)

    assert found is expected


def test_test_functions_outside_test_files_are_not_measured():
    module = python.analyze(AAA, "src/orders.py")

    (function,) = module.children
    assert "test_phase_count" not in function.metrics


def test_boolean_operations_of_bools_are_bools():
    source = "def is_valid(x):\n    return x > 0 and not x > 9\n"

    metrics = _metrics(source, "is_valid")

    assert metrics["boolean_validator"] is True


def test_boolean_operations_of_values_are_not_bools():
    source = "def validated(x):\n    return x or default()\n"

    metrics = _metrics(source, "validated")

    assert metrics["boolean_validator"] is False
