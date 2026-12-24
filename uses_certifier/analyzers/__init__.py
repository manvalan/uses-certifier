# uses-cert: stamp-file GOLD 1AE8-0D9A-1C7C-B6DD
"""Choice of analyser by source file extension."""
from pathlib import Path

from . import generic, python

PYTHON_SUFFIXES = {".py", ".pyw"}


# uses-cert: stamp GOLD E86A-9E52-BE61-82B2
def is_supported(path):
    """True when the certifier can analyse the file."""
    path = Path(path)
    return path.suffix in PYTHON_SUFFIXES or generic.supports(path)


# uses-cert: stamp GOLD DC43-65DD-856F-CB3F
def analyze(path, text, relpath):
    """Analyse a source (stamp lines already removed); return the module
    element."""
    if Path(path).suffix in PYTHON_SUFFIXES:
        return python.analyze(text, relpath)
    return generic.analyze(path, text, relpath)
