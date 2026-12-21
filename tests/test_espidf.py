"""Tests for the ESP-IDF void functions read from the package data file."""
from pathlib import Path

import pytest

from uses_certifier import constants
from uses_certifier.analyzers import espidf


@pytest.fixture
def fresh_cache():
    """Empties the cache of void_functions before and after a test."""
    espidf.void_functions.cache_clear()
    yield
    espidf.void_functions.cache_clear()


@pytest.mark.parametrize("name", [
    "esp_restart",
    "esp_system_abort",
    "esp_log_level_set",
    "esp_deep_sleep_start",
])
def test_known_void_functions_are_listed(name):
    assert name in espidf.void_functions()


@pytest.mark.parametrize("name", [
    "gpio_set_level",
    "esp_wifi_stop",
    "nvs_commit",
    "esp_timer_start_once",
    "esp_ota_mark_app_valid_cancel_rollback",
])
def test_functions_returning_error_codes_are_not_listed(name):
    assert name not in espidf.void_functions()


def test_every_name_has_an_error_prefix():
    assert all(name.startswith(constants.CPP_ERROR_PREFIXES)
               for name in espidf.void_functions())


def test_every_name_is_a_plain_identifier():
    assert all(name and name.isidentifier()
               for name in espidf.void_functions())


def test_comments_and_blank_lines_are_not_names(tmp_path):
    data = tmp_path / "names.txt"
    data.write_text("# a comment\n\nesp_one\n  esp_two  \n", encoding="utf-8")
    assert espidf._read_names(data) == frozenset({"esp_one", "esp_two"})


def test_missing_file_gives_an_empty_set(tmp_path):
    assert espidf._read_names(tmp_path / "absent.txt") == frozenset()


def test_missing_data_file_gives_an_empty_set(monkeypatch, fresh_cache):
    monkeypatch.setattr(espidf, "_data_path",
                        lambda: Path("/nonexistent/void.txt"))
    assert espidf.void_functions() == frozenset()
