"""End-to-end test of UsesCertifier.cmake on a small C++ project."""
import shutil
import subprocess

import pytest

from uses_certifier.cli import main
from uses_certifier.config import CERTIFICATE as CERT

from conftest import RULES

CMAKE = shutil.which("cmake")
CERTIFIER = shutil.which("uses-certifier")
COMPILER = shutil.which("c++") or shutil.which("g++")
pytestmark = pytest.mark.skipif(
    not (CMAKE and CERTIFIER and COMPILER),
    reason="needs cmake, a C++ compiler and uses-certifier on the PATH")

TOP = """\
cmake_minimum_required(VERSION 3.19)
project(demo CXX)
include({module})
uses_certifier_check()
add_subdirectory(lib)
add_executable(demo main.cpp)
target_link_libraries(demo PRIVATE greet)
"""
LIB = "add_library(greet STATIC greet.cpp)\n"
GREET = """\
int greet(int times)
{
    return times * 2;
}
"""
MAIN = """\
int greet(int times);

int main()
{
    return greet(0);
}
"""


@pytest.fixture
def cpp_project(project, tmp_path_factory):
    """A certified C++ project with a library in a subdirectory, and the
    folder where it is built."""
    module = subprocess.check_output([CERTIFIER, "cmake-module"], text=True)
    root = project({
        ".uses-certifier.yaml": "min_level: gold\n",
        "CMakeLists.txt": TOP.format(module=module.strip()),
        "main.cpp": MAIN, "lib/CMakeLists.txt": LIB,
        "lib/greet.cpp": GREET})
    assert main(["certify", str(root), "--rules", str(RULES),
                 "--certificate", str(root / CERT)]) == 0
    build = tmp_path_factory.mktemp("build")
    subprocess.run([CMAKE, "-S", root, "-B", build], check=True,
                   capture_output=True)
    return root, build


def build(folder):
    """Build the project; (return code, output)."""
    done = subprocess.run([CMAKE, "--build", folder], capture_output=True,
                          text=True)
    return done.returncode, done.stdout + done.stderr


def test_certified_code_builds(cpp_project):
    _, folder = cpp_project
    code, output = build(folder)
    assert code == 0, output
    assert "Certification check OK" in output


def test_changed_code_stops_the_build(cpp_project):
    root, folder = cpp_project
    (root / "lib" / "greet.cpp").write_text(GREET.replace("2", "3"))
    code, output = build(folder)
    assert code != 0
    assert "INVALID      lib/greet.cpp:greet" in output
    assert not list(folder.rglob("*greet.a"))


def test_authorized_code_builds_and_is_reported(cpp_project):
    root, folder = cpp_project
    (root / "lib" / "greet.cpp").write_text(GREET.replace("2", "3"))
    assert main(["authorize", str(root / CERT), "--reason", "hotfix",
                 "--by", "Ann"]) == 0
    code, output = build(folder)
    assert code == 0, output
    assert "AUTHORIZED   invalid lib/greet.cpp:greet: hotfix" in output


def add_compiled(root, folder, source):
    """Make the demo program compile one more source; configure again."""
    path = root / source
    path.parent.mkdir(exist_ok=True)
    path.write_text("int extra()\n{\n    return 1;\n}\n")
    top = root / "CMakeLists.txt"
    top.write_text(top.read_text() +
                   f"target_sources(demo PRIVATE {source})\n")
    subprocess.run([CMAKE, folder], check=True, capture_output=True)


@pytest.mark.parametrize("source", ["vendor/v.cpp", "../outside.cpp"])
def test_compiled_code_outside_the_certificate_fails(cpp_project, source):
    root, folder = cpp_project
    config = root / ".uses-certifier.yaml"
    config.write_text(config.read_text() + "exclude: ['vendor/*']\n")
    add_compiled(root, folder, source)
    code, output = build(folder)
    assert code != 0
    assert f"UNCERTIFIED  {source}" in output
    assert not list(folder.rglob("demo"))


def test_generated_and_object_library_sources_build(cpp_project):
    root, folder = cpp_project
    (root / "CMakeLists.txt").write_text(
        (root / "CMakeLists.txt").read_text() + """
file(WRITE ${CMAKE_BINARY_DIR}/made.cpp "int made() { return 0; }")
add_library(parts OBJECT ${CMAKE_BINARY_DIR}/made.cpp)
target_sources(demo PRIVATE $<TARGET_OBJECTS:parts>
               $<$<CONFIG:Debug>:debug_only.cpp>)
""")
    subprocess.run([CMAKE, folder], check=True, capture_output=True)
    code, output = build(folder)
    assert code == 0, output


@pytest.mark.skipif(not shutil.which("ninja"), reason="needs ninja")
def test_multi_config_generators_are_checked(cpp_project, tmp_path_factory):
    root, _ = cpp_project
    folder = tmp_path_factory.mktemp("multi")
    subprocess.run([CMAKE, "-S", root, "-B", folder, "-G",
                    "Ninja Multi-Config"], check=True, capture_output=True)
    assert build(folder)[0] == 0
    add_compiled(root, folder, "../outside.cpp")
    assert build(folder)[0] != 0
