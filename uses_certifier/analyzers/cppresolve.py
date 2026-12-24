# uses-cert: stamp-file GOLD B869-64AB-8DCE-F660
"""Pairing of C++ headers and sources by file name and folder layout.

Only the file system is consulted: no parsing. Two files pair when they
have the same stem; the folders searched follow the usual layouts, with
``include/`` for headers and ``src/`` for sources.
"""
from pathlib import Path

from ..constants import (
    CPP_HEADER_SEARCH_DEPTH,
    CPP_INCLUDE_DIR,
    CPP_SOURCE_DIR,
    CPP_SOURCE_SUFFIXES,
    HEADER_SUFFIXES,
)


# uses-cert: stamp GOLD 1E8A-19F6-612F-4B3F
def resolve_header(source_path, limit=None):
    """Return the header that pairs with a C++ source, or None.

    The header has the stem of the source. It is searched in the source
    folder first, then in ``include/`` of the source folder and of its
    parents, up to CPP_HEADER_SEARCH_DEPTH levels above. When ``limit``
    is given, the search never climbs above that folder.
    """
    source = Path(source_path).resolve()
    bound = _bound(limit)
    if not _is_within(source.parent, bound):
        return None
    for folder in _search_folders(source.parent, bound, CPP_INCLUDE_DIR):
        hits = _named_files(folder, source.stem, HEADER_SUFFIXES)
        if hits:
            return hits[0]
    return None


# uses-cert: stamp GOLD 2BF9-6441-BED9-EED1
def resolve_sources(header_path):
    """Return the sources that pair with a C++ header, sorted.

    A source has the stem of the header. It is searched in the header
    folder, then in ``src/`` of the header folder and of its parents, up
    to CPP_HEADER_SEARCH_DEPTH levels above.
    """
    header = Path(header_path).resolve()
    found = set()
    for folder in _search_folders(header.parent, None, CPP_SOURCE_DIR):
        found.update(_named_files(folder, header.stem, CPP_SOURCE_SUFFIXES))
    return sorted(found)


# uses-cert: stamp GOLD 30BE-184C-C92A-8448
def _bound(limit):
    """Resolved limit folder, or None when the search is not bounded."""
    return None if limit is None else Path(limit).resolve()


# uses-cert: stamp GOLD 6675-CF08-BF9E-9AA9
def _is_within(folder, bound):
    """True when ``folder`` lies at or below ``bound`` (or there is none)."""
    return bound is None or folder == bound or bound in folder.parents


# uses-cert: stamp GOLD 06B1-7E9E-26A6-7446
def _search_folders(folder, bound, name):
    """``folder``, then ``name`` folders of it and of its parents."""
    folders = [folder]
    for base in _ancestors(folder, bound):
        folders.extend(_named_folders(base, name))
    return folders


# uses-cert: stamp GOLD E0E0-8F59-F66A-8F99
def _ancestors(folder, bound):
    """``folder`` and its parents, up to the depth and the bound."""
    chain = []
    current = folder
    for _ in range(CPP_HEADER_SEARCH_DEPTH + 1):
        chain.append(current)
        if current == bound or current.parent == current:
            break
        current = current.parent
    return chain


# uses-cert: stamp GOLD F3D0-5F30-45DC-7B19
def _named_folders(base, name):
    """``base/name`` and its direct subfolders, sorted, if it exists."""
    folder = base / name
    if not folder.is_dir():
        return []
    subfolders = sorted(path for path in folder.iterdir() if path.is_dir())
    return [folder, *subfolders]


# uses-cert: stamp GOLD 8A73-F093-99D6-CA55
def _named_files(folder, stem, suffixes):
    """Existing files ``folder/stem<suffix>``, in the order of suffixes."""
    candidates = (folder / (stem + suffix) for suffix in suffixes)
    return [path for path in candidates if path.is_file()]
