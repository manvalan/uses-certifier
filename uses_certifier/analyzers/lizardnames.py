# uses-cert: stamp-file GOLD 7A2A-D23C-1494-53C5
"""File names as lizard needs them.

lizard chooses its reader by extension and does not know all the C++
ones (.hxx, .ipp, .ixx...): those files are given to it as plain C++.
"""
from pathlib import Path

import lizard

from ..constants import CPP_READER_SUFFIX, CPP_SUFFIXES


# uses-cert: stamp GOLD 28A0-929A-174D-F5CA
def reader_name(path):
    """The name that makes lizard pick the right reader for a file."""
    path = Path(path)
    if path.suffix.lower() in CPP_SUFFIXES:
        return str(path.with_suffix(CPP_READER_SUFFIX))
    return str(path)


# uses-cert: stamp GOLD FCA0-E4E1-FE9E-51E2
def reader_for(path):
    """The lizard reader of a file, or None when there is none."""
    return lizard.get_reader_for(reader_name(path))


# uses-cert: stamp GOLD D33D-C244-447E-FD93
def functions_of(path, text):
    """The functions that lizard finds in the text of a file."""
    return lizard.analyze_file.analyze_source_code(
        reader_name(path), text).function_list
