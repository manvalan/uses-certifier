# uses-cert: stamp-file GOLD 2B40-C14C-0070-DDE0
"""ESP-IDF functions that return void, read from the data file of the package.

The file holds one function name per line, generated from the public headers
of ESP-IDF. Lines that start with the comment marker and blank lines are
ignored. A missing file means no known void function, never an error.
This module does not import tree_sitter.
"""
import functools
from pathlib import Path

from .. import constants


# uses-cert: stamp GOLD 397F-8E99-10C8-013B
@functools.cache
def void_functions():
    """Names of the ESP-IDF functions known to return void."""
    return _read_names(_data_path())


# uses-cert: stamp GOLD 7E81-4137-FF80-4650
def _data_path():
    """Path of the void-functions data file inside the package."""
    package = Path(__file__).resolve().parent.parent
    return package / constants.CPP_DATA_DIR / constants.CPP_VOID_FUNCTIONS_FILE


# uses-cert: stamp GOLD 12B8-B40E-1101-3359
def _read_names(path):
    """The function names of a data file; an empty set when it is missing."""
    if not path.is_file():
        return frozenset()
    text = path.read_text(encoding="utf-8")
    return frozenset(name for name in map(str.strip, text.splitlines())
                     if _is_name_line(name))


# uses-cert: stamp GOLD 29DB-DB51-202D-8F35
def _is_name_line(line):
    """True for a line that holds a function name, not a comment or blank."""
    return bool(line) and not line.startswith(constants.CPP_DATA_COMMENT)
