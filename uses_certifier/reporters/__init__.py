# uses-cert: stamp-file GOLD 8BF0-1940-FCD7-6618
"""Output formats of the certifier."""
from . import console, markdown, sarif

FORMATS = {
    "console": console.render,
    "markdown": markdown.render,
    "sarif": sarif.render,
}
