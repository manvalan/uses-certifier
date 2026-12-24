# uses-cert: stamp-file GOLD 2F03-B266-C03A-EAD4
"""File names as lizard needs them.

lizard chooses its reader by extension and does not know all the C++
ones (.hxx, .ipp, .ixx...): those files are given to it as plain C++.
"""
from pathlib import Path

import lizard

from ..constants import CPP_READER_SUFFIX, CPP_SUFFIXES


# uses-cert: stamp GOLD A89D-5686-1986-2166
def reader_name(path):
    """The name that makes lizard pick the right reader for a file."""
    path = Path(path)
    if path.suffix.lower() in CPP_SUFFIXES:
        return str(path.with_suffix(CPP_READER_SUFFIX))
    return str(path)


# uses-cert: stamp GOLD D2D4-F581-D79B-4A45
def reader_for(path):
    """The lizard reader of a file, or None when there is none."""
    return lizard.get_reader_for(reader_name(path))


# uses-cert: stamp GOLD 3921-5DFD-15C6-BBD6
def functions_of(path, text):
    """The functions that lizard finds in the text of a file."""
    return lizard.analyze_file.analyze_source_code(
        reader_name(path), text).function_list
