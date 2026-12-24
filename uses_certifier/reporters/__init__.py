# uses-cert: stamp-file GOLD EACA-C84C-09F6-4555
"""Output formats of the certifier."""
from . import console, markdown, sarif

FORMATS = {
    "console": console.render,
    "markdown": markdown.render,
    "sarif": sarif.render,
}
