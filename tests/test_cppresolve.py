"""Tests for the C++ header <-> source lookup on the file system (0.7).

A source resolves to the header with the same stem, searched in its own
folder, then in ``include/`` (and its subfolders) of the source folder
and of its parents. A header resolves back to the sources with the same
stem, searched in its own folder, then in ``src/`` (and its subfolders)
of the header folder and of its parents.
"""
from uses_certifier.analyzers import cppresolve


def touch(root, *parts):
    """Create an empty file below ``root`` and return its path."""
    path = root.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")
    return path


def test_header_in_same_folder(tmp_path):
    source = touch(tmp_path, "foo.cpp")
    header = touch(tmp_path, "foo.hpp")
    assert cppresolve.resolve_header(source) == header


def test_h_wins_over_hpp_when_both_exist(tmp_path):
    source = touch(tmp_path, "foo.cpp")
    touch(tmp_path, "foo.hpp")
    header = touch(tmp_path, "foo.h")
    assert cppresolve.resolve_header(source) == header


def test_header_in_include_subfolder_next_to_src(tmp_path):
    source = touch(tmp_path, "src", "foo.cpp")
    header = touch(tmp_path, "include", "proj", "foo.hpp")
    assert cppresolve.resolve_header(source) == header


def test_esp_idf_component_layout(tmp_path):
    source = touch(tmp_path, "components", "x", "src", "foo.cpp")
    header = touch(tmp_path, "components", "x", "include", "x", "foo.hpp")
    assert cppresolve.resolve_header(source) == header


def test_missing_header_gives_none(tmp_path):
    source = touch(tmp_path, "src", "foo.cpp")
    assert cppresolve.resolve_header(source) is None


def test_header_with_other_stem_is_ignored(tmp_path):
    source = touch(tmp_path, "foo.cpp")
    touch(tmp_path, "bar.hpp")
    assert cppresolve.resolve_header(source) is None


def test_limit_stops_the_climb(tmp_path):
    source = touch(tmp_path, "proj", "src", "x", "foo.cpp")
    header = touch(tmp_path, "proj", "include", "foo.hpp")
    limited = tmp_path / "proj" / "src"
    assert cppresolve.resolve_header(source, limit=limited) is None
    assert cppresolve.resolve_header(
        source, limit=tmp_path / "proj") == header


def test_sources_in_src_next_to_include(tmp_path):
    header = touch(tmp_path, "include", "proj", "foo.hpp")
    source = touch(tmp_path, "src", "foo.cpp")
    assert cppresolve.resolve_sources(header) == [source]


def test_sources_in_esp_idf_component_layout(tmp_path):
    header = touch(tmp_path, "components", "x", "include", "x", "foo.hpp")
    source = touch(tmp_path, "components", "x", "src", "foo.cpp")
    assert cppresolve.resolve_sources(header) == [source]


def test_source_in_src_subfolder(tmp_path):
    header = touch(tmp_path, "include", "proj", "foo.hpp")
    source = touch(tmp_path, "src", "proj", "foo.cpp")
    assert cppresolve.resolve_sources(header) == [source]


def test_source_in_same_folder(tmp_path):
    header = touch(tmp_path, "foo.h")
    source = touch(tmp_path, "foo.cpp")
    assert cppresolve.resolve_sources(header) == [source]


def test_several_sources_are_sorted(tmp_path):
    header = touch(tmp_path, "include", "foo.hpp")
    cpp = touch(tmp_path, "src", "foo.cpp")
    cc = touch(tmp_path, "src", "foo.cc")
    assert cppresolve.resolve_sources(header) == sorted([cc, cpp])


def test_no_source_gives_empty_list(tmp_path):
    header = touch(tmp_path, "include", "foo.hpp")
    assert cppresolve.resolve_sources(header) == []
