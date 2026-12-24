"""Behaviour that lives on the shared data structures (model.py)."""
from datetime import date

import pytest

from uses_certifier.model import Entity, Rule
from uses_certifier.transition import Transition


def _entity(kind="function", parameters=1):
    """An element of a.py starting at line 5."""
    return Entity(kind=kind, name="f", qualname="C.f", language="python",
                  path="a.py", first_line=5, start_line=6, end_line=9,
                  source_hash="h", metrics={"parameter_count": parameters})


def _rule(previous_threshold):
    """A parameter rule made stricter, with a grace period."""
    return Rule(id="T-002", name="p", title="P", scope="function",
                metric="parameter_count", operator="<=", threshold=1,
                severity="warning", transition=Transition(
                    date(2999, 1, 1), previous_threshold))


def test_identity_names_the_element_whatever_its_code():
    assert _entity().identity() == ("a.py", "function", "C.f")


@pytest.mark.parametrize("kind, line", [("function", 5), ("module", 0)])
def test_stamp_line_is_zero_for_the_file_stamp(kind, line):
    assert _entity(kind).stamp_line == line


@pytest.mark.parametrize("previous, parameters, expected", [
    (None, 9, True), (2, 2, True), (2, 3, False)])
def test_meets_previous_threshold(previous, parameters, expected):
    entity = _entity(parameters=parameters)
    assert _rule(previous).meets_previous_threshold(entity) is expected
