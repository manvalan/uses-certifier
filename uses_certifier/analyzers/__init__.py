# uses-cert: stamp-file GOLD 52E1-FB09-BEF5-E255
"""Choice of analyser by source file extension."""
from pathlib import Path

from . import generic, python

PYTHON_SUFFIXES = {".py", ".pyw"}


# uses-cert: stamp GOLD 437E-8F90-657B-42DB
def is_supported(path):
    """True when the certifier can analyse the file."""
    path = Path(path)
    return path.suffix in PYTHON_SUFFIXES or generic.supports(path)


# uses-cert: stamp GOLD C194-D9D6-D8E8-FB80
def analyze(path, text, relpath):
    """Analyse a source (stamp lines already removed); return the module
    element."""
    if Path(path).suffix in PYTHON_SUFFIXES:
        return python.analyze(text, relpath)
    return generic.analyze(path, text, relpath)
