# uses-cert: stamp-file GOLD 7FB8-C906-303B-C3A2
"""Choice of analyser by source file extension."""
from pathlib import Path

from . import generic, python

PYTHON_SUFFIXES = {".py", ".pyw"}


# uses-cert: stamp GOLD 380D-B3F5-7B90-4B92
def is_supported(path):
    """True when the certifier can analyse the file."""
    path = Path(path)
    return path.suffix in PYTHON_SUFFIXES or generic.supports(path)


# uses-cert: stamp GOLD 40A5-1BF4-B60B-69DE
def analyze(path, text, relpath):
    """Analyse a source (stamp lines already removed); return the module
    element."""
    if Path(path).suffix in PYTHON_SUFFIXES:
        return python.analyze(text, relpath)
    return generic.analyze(path, text, relpath)
