# uses-cert: stamp-file GOLD 6BE9-11C1-503A-12C3
"""Output formats of the certifier."""
from . import console, markdown, sarif

FORMATS = {
    "console": console.render,
    "markdown": markdown.render,
    "sarif": sarif.render,
}
