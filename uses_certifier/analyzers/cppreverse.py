# uses-cert: stamp-file GOLD 8DC5-D400-F38D-64B5
"""Methods defined out of line in the sources paired with a header
(micro-step 0.7C3).

Seen from the header, a class owns the methods that its sources define as
``Class::name``. Each of them is read with its own fingerprint, the lines
of its body alone: the header fingerprint never crosses back into it, so
the analysis of the header and of the source cannot depend on each other.
Sources that cannot be read or do not parse define nothing.
"""
from dataclasses import dataclass
from pathlib import Path

from .. import markers
from ..constants import CPP_SCOPE_SEPARATOR
from ..hashing import lines_digest
from . import cppresolve, cppsyntax, lizardnames


# uses-cert: stamp GOLD 1D69-6418-D89D-8215
@dataclass(frozen=True)
class OutOfLineMethod:
    """A method defined in a source: where it starts, its cyclomatic
    complexity and the fingerprint of its own lines."""

    start_line: int
    cyclomatic_complexity: int
    source_hash: str


# uses-cert: stamp GOLD D923-BFD2-BF0C-F077
def outofline_methods(class_qualname, header_path):
    """Methods defined out of line under a class of a header, taken from
    the sources that pair with the header, in path and line order."""
    methods = []
    for source in cppresolve.resolve_sources(header_path):
        methods.extend(_methods_of_source(source, class_qualname))
    return methods


# uses-cert: stamp GOLD 69EA-54A0-A8A8-8ABA
def _methods_of_source(path, class_qualname):
    """Methods of one source defined under the class; none when the
    source cannot be read or does not parse."""
    text = _read_source(path)
    if text is None or cppsyntax.parse(text).errors:
        return []
    lines = text.splitlines()
    functions = lizardnames.functions_of(path, text)
    return sorted(
        (_method(func, lines) for func in functions
         if _owner(func.name) == class_qualname),
        key=lambda method: method.start_line)


# uses-cert: stamp GOLD D0DC-9D56-095F-C7E0
def _read_source(path):
    """Text of a source without its stamp lines, or None when unreadable."""
    try:
        return markers.strip_stamps(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None


# uses-cert: stamp GOLD 2AEB-EB1B-8134-2273
def _method(func, lines):
    """Out-of-line method of one lizard function, fingerprinted on its
    own lines."""
    span = lines[func.start_line - 1:func.end_line]
    return OutOfLineMethod(
        start_line=func.start_line,
        cyclomatic_complexity=func.cyclomatic_complexity,
        source_hash=lines_digest(span),
    )


# uses-cert: stamp GOLD 21B1-652C-6FE5-C722
def _owner(qualname):
    """Qualified name of the scope a function is defined in; empty when
    the function has none."""
    head, separator, _ = qualname.rpartition(CPP_SCOPE_SEPARATOR)
    return head if separator else ""
