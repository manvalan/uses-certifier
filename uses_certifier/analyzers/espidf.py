# uses-cert: stamp-file GOLD 7950-A2B8-1D71-3B23
"""ESP-IDF functions that return void, read from the data file of the package.

The file holds one function name per line, generated from the public headers
of ESP-IDF. Lines that start with the comment marker and blank lines are
ignored. A missing file means no known void function, never an error.
This module does not import tree_sitter.
"""
import functools
from pathlib import Path

from .. import constants


# uses-cert: stamp GOLD 98BD-5938-ECAD-5B8A
@functools.cache
def void_functions():
    """Names of the ESP-IDF functions known to return void."""
    return _read_names(_data_path())


# uses-cert: stamp GOLD 9C26-F3A2-2041-58F3
def _data_path():
    """Path of the void-functions data file inside the package."""
    package = Path(__file__).resolve().parent.parent
    return package / constants.CPP_DATA_DIR / constants.CPP_VOID_FUNCTIONS_FILE


# uses-cert: stamp GOLD 7F9C-4C1A-F3B6-9742
def _read_names(path):
    """The function names of a data file; an empty set when it is missing."""
    if not path.is_file():
        return frozenset()
    text = path.read_text(encoding="utf-8")
    return frozenset(name for name in map(str.strip, text.splitlines())
                     if _is_name_line(name))


# uses-cert: stamp GOLD 63CC-69C5-250E-2F28
def _is_name_line(line):
    """True for a line that holds a function name, not a comment or blank."""
    return bool(line) and not line.startswith(constants.CPP_DATA_COMMENT)
