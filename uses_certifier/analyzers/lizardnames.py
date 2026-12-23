# uses-cert: stamp-file GOLD 7F54-A41E-52DD-CC4C
"""File names as lizard needs them.

lizard chooses its reader by extension and does not know all the C++
ones (.hxx, .ipp, .ixx...): those files are given to it as plain C++.
"""
from pathlib import Path

import lizard

from ..constants import CPP_READER_SUFFIX, CPP_SUFFIXES


# uses-cert: stamp GOLD A97B-A20B-3D15-5B36
def reader_name(path):
    """The name that makes lizard pick the right reader for a file."""
    path = Path(path)
    if path.suffix.lower() in CPP_SUFFIXES:
        return str(path.with_suffix(CPP_READER_SUFFIX))
    return str(path)


# uses-cert: stamp GOLD A3E4-0898-6255-1483
def reader_for(path):
    """The lizard reader of a file, or None when there is none."""
    return lizard.get_reader_for(reader_name(path))


# uses-cert: stamp GOLD BED8-1285-8929-2B50
def functions_of(path, text):
    """The functions that lizard finds in the text of a file."""
    return lizard.analyze_file.analyze_source_code(
        reader_name(path), text).function_list
