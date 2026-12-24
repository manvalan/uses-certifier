# uses-cert: stamp-file GOLD 31D5-6BF5-7547-8D10
"""File names as lizard needs them.

lizard chooses its reader by extension and does not know all the C++
ones (.hxx, .ipp, .ixx...): those files are given to it as plain C++.
"""
from pathlib import Path

import lizard

from ..constants import CPP_READER_SUFFIX, CPP_SUFFIXES


# uses-cert: stamp GOLD 7B0D-B211-A8D6-7F40
def reader_name(path):
    """The name that makes lizard pick the right reader for a file."""
    path = Path(path)
    if path.suffix.lower() in CPP_SUFFIXES:
        return str(path.with_suffix(CPP_READER_SUFFIX))
    return str(path)


# uses-cert: stamp GOLD C185-C11D-9547-555F
def reader_for(path):
    """The lizard reader of a file, or None when there is none."""
    return lizard.get_reader_for(reader_name(path))


# uses-cert: stamp GOLD 63F4-2875-C081-C19A
def functions_of(path, text):
    """The functions that lizard finds in the text of a file."""
    return lizard.analyze_file.analyze_source_code(
        reader_name(path), text).function_list
