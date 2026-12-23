"""Every usual C++ extension is certified, not only the ones of lizard."""
import pytest

from uses_certifier import analyzers, certifier, config
from uses_certifier.signing import Signer

FUNCTION = "int area(int side)\n{\n    return side * side;\n}\n"
HEADER = """\
/// A square.
class Square {
public:
    /// Its area.
    int area() const;

private:
    int side_;
};
"""
INLINE = """\
inline int Square::area() const
{
    return side_ * side_;
}
"""


@pytest.mark.parametrize("suffix", [
    ".hxx", ".h++", ".c++", ".ipp", ".inl", ".tpp", ".txx", ".ixx",
    ".cppm", ".ccm", ".cxxm", ".c++m", ".mpp"])
def test_the_extension_is_analysed_as_cpp(suffix):
    name = f"shape{suffix}"
    assert analyzers.is_supported(name)
    module = analyzers.analyze(name, FUNCTION, name)
    assert module.language == "cpp"
    assert [c.name for c in module.children] == ["area"]
    assert module.children[0].metrics["max_nesting"] == 0


def test_an_uppercase_extension_is_analysed():
    assert analyzers.is_supported("SHAPE.HXX")


def test_data_files_stay_out():
    assert not analyzers.is_supported("table.inc")


def test_class_fingerprint_covers_its_inline_file(project, rulebook):
    def class_hash():
        cert = certifier.certify(root, rulebook, config.ProjectConfig(),
                                 Signer())
        return next(e.source_hash for e in cert.entities()
                    if e.kind == "class" and e.path == "square.hpp")
    root = project({"square.hpp": HEADER, "square.ipp": INLINE})
    before = class_hash()
    (root / "square.ipp").write_text(INLINE.replace("*", "+"))
    assert class_hash() != before
