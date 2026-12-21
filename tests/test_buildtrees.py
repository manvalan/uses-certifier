"""discover skips recognised build trees and says so; nothing else."""
from uses_certifier import certifier
from uses_certifier.config import ProjectConfig


def _make(root, relpaths):
    for relpath in relpaths:
        path = root / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("int f() { return 1; }\n")


def _found(root):
    return [rel for _, rel in certifier.discover(root, ProjectConfig())]


def test_cmake_build_tree_is_skipped_and_reported(tmp_path, capsys):
    _make(tmp_path, ["src/a.cpp", "t/out/CMakeCache.txt", "t/out/dep/b.cpp"])
    assert _found(tmp_path) == ["src/a.cpp"]
    assert "skipped build tree: t/out" in capsys.readouterr().err


def test_ninja_tree_is_skipped(tmp_path):
    _make(tmp_path, ["src/a.cpp", "o/build.ninja", "o/x/b.cpp"])
    assert _found(tmp_path) == ["src/a.cpp"]


def test_cmakefiles_folder_marks_its_parent(tmp_path):
    _make(tmp_path, ["src/a.cpp", "o/CMakeFiles/x.txt", "o/b.cpp"])
    assert _found(tmp_path) == ["src/a.cpp"]


def test_build_folder_without_marker_is_checked(tmp_path):
    _make(tmp_path, ["host_tests/build/b.cpp"])
    assert _found(tmp_path) == ["host_tests/build/b.cpp"]


def test_gitignored_source_is_still_checked(tmp_path):
    _make(tmp_path, ["src/a.cpp", "src/hidden.cpp"])
    (tmp_path / ".gitignore").write_text("src/hidden.cpp\n")
    assert _found(tmp_path) == ["src/a.cpp", "src/hidden.cpp"]
