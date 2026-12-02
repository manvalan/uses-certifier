# uses-cert: stamp-file GOLD 29D3-9B7A-8F1A-C2B9
"""Choice of analyser by source file extension."""
from pathlib import Path

from . import generic, python

PYTHON_SUFFIXES = {".py", ".pyw"}


# uses-cert: stamp GOLD DD5E-4528-3D3B-9375
def is_supported(path):
    """True when the certifier can analyse the file."""
    path = Path(path)
    return path.suffix in PYTHON_SUFFIXES or generic.supports(path)


# uses-cert: stamp GOLD 6761-7069-052E-3486
def analyze(path, text, relpath):
    """Analyse a source (stamp lines already removed); return the module
    element."""
    if Path(path).suffix in PYTHON_SUFFIXES:
        return python.analyze(text, relpath)
    return generic.analyze(path, text, relpath)
