# uses-cert: stamp-file GOLD 5661-098B-5775-91AC
"""Out-of-line C++ methods grouped under the class their header declares
(micro-step 0.7C2).

A function defined in a source file as ``Owner::name`` joins the class
``Owner`` declared in the header that pairs with the source. The header
is read for its declarations only: a header that cannot be read or does
not parse declares nothing, and its functions stay children of the module.
"""
from dataclasses import dataclass
from pathlib import Path

from .. import markers
from ..constants import CPP_SCOPE_SEPARATOR
from ..hashing import lines_digest
from ..model import Entity
from . import cppclasses, cppdocs, cppresolve, cppsyntax


# uses-cert: stamp GOLD 76CA-CC35-D982-5776
@dataclass(frozen=True)
class ClassDecl:
    """A class declared in a header: what the parser found and the
    fingerprint of the lines that declare it."""

    info: cppclasses.ClassInfo
    digest: str
    field_names: frozenset


# uses-cert: stamp GOLD 19B0-DA1D-D679-7A47
def header_classes(path):
    """Classes declared in the header paired with a C++ source, by qualname.

    Empty when the file is itself a header, when no header pairs with it,
    or when the header cannot be read or has syntax errors.
    """
    if cppdocs.is_header(path):
        return {}
    header = cppresolve.resolve_header(Path(path))
    if header is None:
        return {}
    return _declarations(header)


# uses-cert: stamp GOLD D655-4A0A-98FC-C4FA
def _declarations(header):
    """Classes of a header file, by qualname; empty when it is unreadable
    or does not parse."""
    try:
        text = markers.strip_stamps(header.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return {}
    syntax = cppsyntax.parse(text)
    if syntax.errors:
        return {}
    lines = text.splitlines()
    source = text.encode("utf-8")
    infos = cppclasses.classes(syntax.root, source)
    return {info.qualname: ClassDecl(
                info, _declaration_digest(info, lines),
                cppclasses.field_names(info.node, source))
            for info in infos}


# uses-cert: stamp GOLD A186-CDDA-B24E-4E9E
def _declaration_digest(info, lines):
    """Fingerprint of the lines that declare a class in the header."""
    start = cppsyntax.declaration_start_row(info.node)
    end = info.node.end_point.row + 1
    return lines_digest(lines[start - 1:end])


# uses-cert: stamp GOLD 8691-23C5-BF47-1E8A
@dataclass(frozen=True)
class CppSource:
    """A C++ source being analysed: its text, and the path that locates
    the header paired with it."""

    text: str
    path: object


# uses-cert: stamp GOLD D0E0-D719-8994-4593
def attach_methods(functions, declarations, module):
    """Split the functions of a source into the free ones and the class
    elements of the header classes they belong to.

    A function whose owner is a class of the header becomes a method of
    a class element; every other function is returned as free.
    """
    free, groups = _group_by_owner(functions, declarations)
    return free, _owned_classes(groups, declarations, module)


# uses-cert: stamp GOLD A1F3-77BF-8AF3-9C14
def _group_by_owner(functions, declarations):
    """Free functions, and the functions grouped by the header class that
    owns them, by qualname."""
    free, groups = [], {}
    for func in functions:
        owner = _owner(func.qualname)
        if owner in declarations:
            groups.setdefault(owner, []).append(func)
        else:
            free.append(func)
    return free, groups


# uses-cert: stamp GOLD 98AF-4387-CF0A-BEF1
def _owned_classes(groups, declarations, module):
    """One class element for each header class that has methods here."""
    return [_class_element(methods, declarations[owner], module)
            for owner, methods in groups.items()]


# uses-cert: stamp GOLD B1B9-0265-2B4F-022A
def _owner(qualname):
    """Qualified name of the scope a function is defined in; empty when
    the function has none."""
    head, separator, _ = qualname.rpartition(CPP_SCOPE_SEPARATOR)
    return head if separator else ""


# uses-cert: stamp GOLD 303C-F5BA-5527-3DA4
def _class_element(methods, decl, module):
    """Class element of a source for the methods of one header class.

    Its metrics stay on the header: here only the length is measured.
    Each method is fingerprinted with the declaration, so that a change in
    the header invalidates it.
    """
    for method in methods:
        method.source_hash = lines_digest([method.source_hash, decl.digest])
    start = min(method.start_line for method in methods)
    end = max(method.end_line for method in methods)
    qualname = decl.info.qualname
    return Entity(
        kind="class", name=qualname.split(CPP_SCOPE_SEPARATOR)[-1],
        qualname=qualname, language=module.language, path=module.path,
        first_line=start, start_line=start, end_line=end, synthetic=True,
        source_hash=lines_digest(
            [method.source_hash for method in methods] + [decl.digest]),
        children=methods,
        metrics={"length_lines": end - start + 1},
    )


# uses-cert: stamp GOLD D36D-B0C6-BB60-A00C
def owner_fields(declarations, qualname):
    """Data members of the header class that owns a function, found by the
    qualified name of the function; none when the owner is not a header
    class."""
    decl = declarations.get(_owner(qualname))
    return frozenset() if decl is None else decl.field_names
