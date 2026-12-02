"""Metrics of the API design rules (AD-001 to AD-004)."""
import pytest

from uses_certifier import analyzers
from uses_certifier.analyzers import apimetrics

PY = '''
class Counter:
    def next_id(self):
        self.count += 1
        return self.count

    def advance(self):
        self.count += 1

    def current(self):
        return self.count

    def fluent(self, step):
        self.step = step
        return self

    def __iadd__(self, other):
        self.count += other
        return self

    def store(self, key, value):
        self.table[key] = value
        return value

    def build(self):
        def inner():
            return 1
        self.ready = True
        return None


def load(path):
    try:
        return open(path).read()
    except OSError:
        pass
    for line in path:
        try:
            yield int(line)
        except ValueError:
            continue
    try:
        return 1
    except KeyError:
        ...
    except IndexError as exc:
        raise RuntimeError("bad") from exc


def bump():
    global TOTAL
    TOTAL += 1
'''

CPP = """
int parse(const std::string& s) {
    try { return std::stoi(s); }
    catch (const std::exception&) { }
    try { return 0; } catch (...) {
        // nothing to do
    }
    try { return 1; } catch (int e) { log(e); }
    return -1;
}
void processData(int x) { }
void apply_discounts(int x) { }
"""


def _functions(name, text):
    module = analyzers.analyze(name, text, name)
    return {e.qualname: e.metrics for e in module.walk()
            if e.kind == "function"}


@pytest.mark.parametrize("name", [
    "process", "execute", "handle", "run", "do_it", "processData",
    "HandleItem", "perform_task", "Execute", "manage_all",
])
def test_generic_names(name):
    assert apimetrics.is_generic_name(name)


@pytest.mark.parametrize("name", [
    "apply_discounts", "process_order", "handleClick", "run_tests",
    "data", "__call__", "render", "item_count", "",
])
def test_specific_names(name):
    assert not apimetrics.is_generic_name(name)


def test_python_command_query_separation():
    found = _functions("c.py", PY)
    mixed = {name for name, m in found.items()
             if m["mixes_command_and_query"]}
    assert mixed == {"Counter.next_id", "Counter.store"}


def test_python_swallowed_errors_and_globals():
    found = _functions("c.py", PY)
    assert found["load"]["swallowed_errors"] == 3
    assert found["Counter.next_id"]["swallowed_errors"] == 0
    assert found["bump"]["global_statements"] == 1
    assert found["load"]["global_statements"] == 0


def test_python_generic_name_metric():
    found = _functions("p.py", "def process(x):\n    return x\n")
    assert found["process"]["generic_name"] is True


def test_cpp_metrics():
    found = _functions("p.cpp", CPP)
    assert found["parse"]["swallowed_errors"] == 2
    assert found["processData"]["generic_name"] is True
    assert found["apply_discounts"]["generic_name"] is False
    assert found["apply_discounts"]["swallowed_errors"] == 0
