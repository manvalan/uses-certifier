"""Magic number detection (CC-013 and CC-014)."""
import pytest

from uses_certifier import analyzers, certifier, config, rules
from uses_certifier.analyzers import literals
from uses_certifier.signing import Signer

from conftest import RULES

ASTRO_CPP = """\
#include "astro_internal.hpp"
#include <cmath>

namespace solarscope::astro::detail {

double mean_obliquity_deg(double centuries)
{
    const double t = centuries;
    return 23.0 + 26.0 / 60.0 + 21.448 / 3600.0 -
           (46.8150 * t + 0.00059 * t * t -
            0.001813 * t * t * t) / 3600.0;
}

double nutation_longitude_arcsec(double centuries)
{
    const double t = centuries;
    const double node = 125.04452 * kDegToRad;
    return -17.20 * std::sin(node) + 0.21 * std::sin(2.0 * node);
}

double twice(double x) { return 2.0 * x + 0 - 1u; }

} // namespace solarscope::astro::detail
"""

CONSTANTS_HPP = """\
#pragma once
namespace astro {
constexpr double kObliquityArcsec = 21.448;
constexpr double kDegToRad = 3.14159265358979 / 180.0;
}
"""

MIXED_CPP = """\
#include <array>
#if __cplusplus >= 201703L
static const int kLimit = 10;
#endif
#define SIZE 64
// 42 in a comment does not count
int f(int x) { return x + int32_t(0) + 'a' + 1'000 + 0xFFu; }
const char* name() { return "version 3.5"; }
"""

PY = '''
LIMIT = 10


def scale(x, factor=3.5):
    """Uses numbers."""
    return x * factor * 2 + 0.5 - 1 + 0


def flags():
    """Booleans are not numbers."""
    return [True, False, 1.0, -2, 0x0]
'''

PY_CONSTANTS = '''
"""Constants only."""
LIMIT = 10
RATIO = 0.25


class Sizes:
    """Constants grouped in a namespace."""

    SMALL = 3
'''


def _analyse(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text)
    return analyzers.analyze(path, text, name)


def _functions(module):
    return {e.name: e.metrics.get("magic_numbers") for e in module.walk()
            if e.kind == "function"}


@pytest.mark.parametrize("value, trivial", [
    (0, True), (1, True), (2, True), (-1, True), (2.0, True),
    (3, False), (0.5, False), (-17.2, False), (100, False)])
def test_trivial_values(value, trivial):
    assert literals.is_trivial(value) is trivial


@pytest.mark.parametrize("text, value", [
    ("23.0", 23.0), ("1'000", 1000), ("0xFFu", 255), ("0b101", 5),
    ("2.0f", 2.0), ("1e-3", 0.001), (".5", 0.5), ("10UL", 10)])
def test_c_literal_value(text, value):
    assert literals.c_literal_value(text) == value


def test_cpp_function_literals_are_counted(tmp_path):
    module = _analyse(tmp_path, "astro.cpp", ASTRO_CPP)
    found = _functions(module)
    assert found["mean_obliquity_deg"] == 9
    assert found["nutation_longitude_arcsec"] == 3
    assert found["twice"] == 0
    assert module.metrics["magic_numbers"] == 0


def test_cpp_header_without_functions_is_a_constants_file(tmp_path):
    module = _analyse(tmp_path, "astro_coefficients.hpp", CONSTANTS_HPP)
    assert module.metrics["magic_numbers"] == 0


def test_cpp_ignores_comments_strings_and_directives(tmp_path):
    module = _analyse(tmp_path, "mixed.cpp", MIXED_CPP)
    assert _functions(module) == {"f": 2, "name": 0}
    # kLimit = 10 and #define SIZE 64; #if and the comment are ignored.
    assert module.metrics["magic_numbers"] == 2


def test_python_literals(tmp_path):
    module = _analyse(tmp_path, "scale.py", PY)
    assert _functions(module) == {"scale": 2, "flags": 0}
    assert module.metrics["magic_numbers"] == 1


def test_python_constants_module_is_exempt(tmp_path):
    module = _analyse(tmp_path, "limits.py", PY_CONSTANTS)
    assert module.metrics["magic_numbers"] == 0


def test_other_languages_are_not_measured(tmp_path):
    module = _analyse(tmp_path, "app.js", "function f() { return 42; }\n")
    assert "magic_numbers" not in module.metrics


MAGIC_RULES = """\
ruleset: magic
version: 1.0.0
rules:
  - {id: CC-013, name: no-magic-numbers, title: No magic numbers,
     scope: function, metric: magic_numbers, operator: "==",
     threshold: 0, severity: error}
  - {id: CC-014, name: constants-files, title: Constants files,
     scope: module, metric: magic_numbers, operator: "==",
     threshold: 0, severity: error}
"""


def test_magic_numbers_take_gold_away(tmp_path):
    rules_root = tmp_path / "rules-root"
    (rules_root / "rules").mkdir(parents=True)
    (rules_root / "rules" / "magic.yaml").write_text(MAGIC_RULES)
    (rules_root / "certification.yaml").write_text(
        (RULES / "certification.yaml").read_text())
    src = tmp_path / "src"
    src.mkdir()
    (src / "astro.cpp").write_text(ASTRO_CPP)
    (src / "astro_coefficients.hpp").write_text(CONSTANTS_HPP)
    book = rules.load(rules_root, config.ProjectConfig())
    cert = certifier.certify(src, book, config.ProjectConfig(), Signer())
    levels = {m.path: m.level for m in cert.modules}
    assert levels == {"astro.cpp": "none",
                      "astro_coefficients.hpp": "gold"}
