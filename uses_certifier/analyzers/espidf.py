# uses-cert: stamp-file GOLD 904D-4C71-8245-3AE4
"""ESP-IDF functions that return void, read from the data file of the package.

The file holds one function name per line, generated from the public headers
of ESP-IDF. Lines that start with the comment marker and blank lines are
ignored. A missing file means no known void function, never an error.
This module does not import tree_sitter.
"""
import functools
from pathlib import Path

from .. import constants


# uses-cert: stamp GOLD 3341-E9B8-A54B-FDAF
@functools.cache
def void_functions():
    """Names of the ESP-IDF functions known to return void."""
    return _read_names(_data_path())


# uses-cert: stamp GOLD 1AE3-C654-911D-7C85
def _data_path():
    """Path of the void-functions data file inside the package."""
    package = Path(__file__).resolve().parent.parent
    return package / constants.CPP_DATA_DIR / constants.CPP_VOID_FUNCTIONS_FILE


# uses-cert: stamp GOLD C0DC-6025-F89A-916B
def _read_names(path):
    """The function names of a data file; an empty set when it is missing."""
    if not path.is_file():
        return frozenset()
    text = path.read_text(encoding="utf-8")
    return frozenset(name for name in map(str.strip, text.splitlines())
                     if _is_name_line(name))


# uses-cert: stamp GOLD 02E9-81B3-2B6E-8029
def _is_name_line(line):
    """True for a line that holds a function name, not a comment or blank."""
    return bool(line) and not line.startswith(constants.CPP_DATA_COMMENT)
