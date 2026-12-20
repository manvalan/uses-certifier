# uses-cert: stamp-file GOLD 706C-0FDC-AF77-F56B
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

import lizard

from .. import markers
from ..constants import CPP_SCOPE_SEPARATOR
from ..hashing import lines_digest
from . import cppresolve, cppsyntax


# uses-cert: stamp GOLD 90A6-A053-E198-1E1B
@dataclass(frozen=True)
class OutOfLineMethod:
    """A method defined in a source: where it starts, its cyclomatic
    complexity and the fingerprint of its own lines."""

    start_line: int
    cyclomatic_complexity: int
    source_hash: str


# uses-cert: stamp GOLD FABA-FF75-636A-52CF
def outofline_methods(class_qualname, header_path):
    """Methods defined out of line under a class of a header, taken from
    the sources that pair with the header, in path and line order."""
    methods = []
    for source in cppresolve.resolve_sources(header_path):
        methods.extend(_methods_of_source(source, class_qualname))
    return methods


# uses-cert: stamp GOLD 222C-EC2F-B11A-7D43
def _methods_of_source(path, class_qualname):
    """Methods of one source defined under the class; none when the
    source cannot be read or does not parse."""
    text = _read_source(path)
    if text is None or cppsyntax.parse(text).errors:
        return []
    lines = text.splitlines()
    functions = lizard.analyze_file.analyze_source_code(
        str(path), text).function_list
    return sorted(
        (_method(func, lines) for func in functions
         if _owner(func.name) == class_qualname),
        key=lambda method: method.start_line)


# uses-cert: stamp GOLD 3D83-832E-9631-3050
def _read_source(path):
    """Text of a source without its stamp lines, or None when unreadable."""
    try:
        return markers.strip_stamps(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None


# uses-cert: stamp GOLD 6989-F561-EEB8-FFBE
def _method(func, lines):
    """Out-of-line method of one lizard function, fingerprinted on its
    own lines."""
    span = lines[func.start_line - 1:func.end_line]
    return OutOfLineMethod(
        start_line=func.start_line,
        cyclomatic_complexity=func.cyclomatic_complexity,
        source_hash=lines_digest(span),
    )


# uses-cert: stamp GOLD C5BC-2F02-A8FE-F107
def _owner(qualname):
    """Qualified name of the scope a function is defined in; empty when
    the function has none."""
    head, separator, _ = qualname.rpartition(CPP_SCOPE_SEPARATOR)
    return head if separator else ""
