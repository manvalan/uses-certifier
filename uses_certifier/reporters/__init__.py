# uses-cert: stamp-file GOLD AE1F-8C73-599F-2E4A
"""Output formats of the certifier."""
from . import console, markdown, sarif

FORMATS = {
    "console": console.render,
    "markdown": markdown.render,
    "sarif": sarif.render,
}
