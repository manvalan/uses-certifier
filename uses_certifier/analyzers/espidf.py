# uses-cert: stamp-file GOLD 9D26-5D48-A938-8AD3
"""ESP-IDF functions that return void, read from the data file of the package.

The file holds one function name per line, generated from the public headers
of ESP-IDF. Lines that start with the comment marker and blank lines are
ignored. A missing file means no known void function, never an error.
This module does not import tree_sitter.
"""
import functools
from pathlib import Path

from .. import constants


# uses-cert: stamp GOLD 2009-5E77-A503-3000
@functools.cache
def void_functions():
    """Names of the ESP-IDF functions known to return void."""
    return _read_names(_data_path())


# uses-cert: stamp GOLD 7F1F-1F97-DC38-2317
def _data_path():
    """Path of the void-functions data file inside the package."""
    package = Path(__file__).resolve().parent.parent
    return package / constants.CPP_DATA_DIR / constants.CPP_VOID_FUNCTIONS_FILE


# uses-cert: stamp GOLD 5FCE-6A36-45F9-1AB5
def _read_names(path):
    """The function names of a data file; an empty set when it is missing."""
    if not path.is_file():
        return frozenset()
    text = path.read_text(encoding="utf-8")
    return frozenset(name for name in map(str.strip, text.splitlines())
                     if _is_name_line(name))


# uses-cert: stamp GOLD 135E-6B14-AA74-8121
def _is_name_line(line):
    """True for a line that holds a function name, not a comment or blank."""
    return bool(line) and not line.startswith(constants.CPP_DATA_COMMENT)
