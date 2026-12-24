"""Sources compiled by the build but unknown to the certificate."""
import pytest

from uses_certifier import compiled
from uses_certifier.cli import main
from uses_certifier.config import CERTIFICATE as CERT

from conftest import RULES

CPP = "int one()\n{\n    return 1;\n}\n"


@pytest.fixture
def certified(project):
    """A certified project whose configuration excludes a folder."""
    root = project({
        ".uses-certifier.yaml": "min_level: gold\nexclude: ['vendor/*']\n",
        "src/a.cpp": CPP, "vendor/v.cpp": CPP})
    assert main(["certify", str(root), "--rules", str(RULES),
                 "--certificate", str(root / CERT)]) == 0
    return root


def listing(root, sources, folder=None):
    """Listing file of one target defined in folder (default: root)."""
    path = root / "out" / "sources.txt"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"{root / 'out'}\n{folder or root}\t{sources}\n")
    return path


def names(root, sources, folder=None):
    """Names of the compiled sources outside the certificate."""
    text = listing(root, sources, folder).read_text()
    return compiled.uncovered(compiled.parse(text), root, ["src/a.cpp"])


def test_certified_sources_are_covered(certified):
    assert names(certified, f"src/a.cpp;{certified}/src/a.cpp") == []


def test_excluded_and_outside_sources_are_not_covered(certified):
    found = names(certified, "vendor/v.cpp;../other/o.cpp;src/a.cpp")
    assert found == ["../other/o.cpp", "vendor/v.cpp"]


def test_generated_files_objects_and_data_are_left_out(certified):
    assert names(certified, "out/moc.cpp;x.o;table.txt;logo.qrc") == []


def test_targets_of_other_projects_are_left_out(certified):
    assert names(certified, "f.cpp", certified / "out" / "_deps") == []
    assert names(certified, "f.cpp", certified.parent / "other") == []


def test_a_build_inside_the_sources_hides_nothing(certified):
    text = f"{certified}\n{certified}\tvendor/v.cpp\n"
    found = compiled.uncovered(compiled.parse(text), certified, [])
    assert found == ["vendor/v.cpp"]


def test_a_target_without_sources_is_accepted(certified):
    assert names(certified, "") == []


def run(root, sources, command="check", *options):
    """Run check or authorize with a listing."""
    return main([command, str(root / CERT), *options, "--compiled",
                 str(listing(root, sources))])


def test_check_fails_on_an_excluded_source(certified, capsys):
    assert run(certified, "src/a.cpp") == 0
    assert run(certified, "src/a.cpp;vendor/v.cpp") == 1
    assert "UNCERTIFIED  vendor/v.cpp" in capsys.readouterr().out


def test_a_new_source_is_reported_once(certified, capsys):
    (certified / "src" / "b.cpp").write_text(CPP)
    assert run(certified, "src/b.cpp") == 1
    assert capsys.readouterr().out.count("src/b.cpp") == 1


def test_a_person_can_authorize_a_compiled_source(certified, capsys):
    assert run(certified, "vendor/v.cpp", "authorize",
               "--reason", "vendored", "--by", "Ann") == 0
    assert run(certified, "vendor/v.cpp") == 0
    assert "AUTHORIZED   uncertified vendor/v.cpp" in (
        capsys.readouterr().out)


def test_a_missing_listing_fails(certified):
    assert main(["check", str(certified / CERT), "--compiled",
                 str(certified / "absent.txt")]) != 0
