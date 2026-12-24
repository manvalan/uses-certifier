# uses-cert: stamp-file GOLD 138E-A2FC-D541-641A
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


# uses-cert: stamp GOLD 5D36-C0A6-8789-32F9
@dataclass(frozen=True)
class ClassDecl:
    """A class declared in a header: what the parser found and the
    fingerprint of the lines that declare it."""

    info: cppclasses.ClassInfo
    digest: str
    field_names: frozenset


# uses-cert: stamp GOLD FAB1-5C90-982D-3BF6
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


# uses-cert: stamp GOLD FA0E-DE3E-53D8-6117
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


# uses-cert: stamp GOLD D142-8C09-87D1-7274
def _declaration_digest(info, lines):
    """Fingerprint of the lines that declare a class in the header."""
    start = cppsyntax.declaration_start_row(info.node)
    end = info.node.end_point.row + 1
    return lines_digest(lines[start - 1:end])


# uses-cert: stamp GOLD 8EEC-4F7F-A139-02FC
@dataclass(frozen=True)
class CppSource:
    """A C++ source being analysed: its text, and the path that locates
    the header paired with it."""

    text: str
    path: object


# uses-cert: stamp GOLD 1616-D9D1-B8FC-62AB
def attach_methods(functions, declarations, module):
    """Split the functions of a source into the free ones and the class
    elements of the header classes they belong to.

    A function whose owner is a class of the header becomes a method of
    a class element; every other function is returned as free.
    """
    free, groups = _group_by_owner(functions, declarations)
    return free, _owned_classes(groups, declarations, module)


# uses-cert: stamp GOLD C0E4-4B1B-243F-BE21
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


# uses-cert: stamp GOLD 61BB-70A9-4E02-87DF
def _owned_classes(groups, declarations, module):
    """One class element for each header class that has methods here."""
    return [_class_element(methods, declarations[owner], module)
            for owner, methods in groups.items()]


# uses-cert: stamp GOLD 7D4D-5988-AC40-E678
def _owner(qualname):
    """Qualified name of the scope a function is defined in; empty when
    the function has none."""
    head, separator, _ = qualname.rpartition(CPP_SCOPE_SEPARATOR)
    return head if separator else ""


# uses-cert: stamp GOLD EC29-E1D3-A0A1-8974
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


# uses-cert: stamp GOLD D582-527C-9A1D-6763
def owner_fields(declarations, qualname):
    """Data members of the header class that owns a function, found by the
    qualified name of the function; none when the owner is not a header
    class."""
    decl = declarations.get(_owner(qualname))
    return frozenset() if decl is None else decl.field_names
