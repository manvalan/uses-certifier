# uses-cert: stamp-file GOLD F669-3518-98A4-E7CB
"""Output formats of the certifier."""
from . import console, markdown, sarif

FORMATS = {
    "console": console.render,
    "markdown": markdown.render,
    "sarif": sarif.render,
}
