# uses-cert: stamp-file GOLD A275-78EE-069E-44BE
"""Choice of analyser by source file extension."""
from pathlib import Path

from . import generic, python

PYTHON_SUFFIXES = {".py", ".pyw"}


# uses-cert: stamp GOLD E827-599E-9BA3-4080
def is_supported(path):
    """True when the certifier can analyse the file."""
    path = Path(path)
    return path.suffix in PYTHON_SUFFIXES or generic.supports(path)


# uses-cert: stamp GOLD 55DE-7760-F676-196C
def analyze(path, text, relpath):
    """Analyse a source (stamp lines already removed); return the module
    element."""
    if Path(path).suffix in PYTHON_SUFFIXES:
        return python.analyze(text, relpath)
    return generic.analyze(path, text, relpath)
