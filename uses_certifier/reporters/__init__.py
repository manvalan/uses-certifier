# uses-cert: stamp-file GOLD A82A-4834-C744-ED37
"""Output formats of the certifier."""
from . import console, markdown, sarif

FORMATS = {
    "console": console.render,
    "markdown": markdown.render,
    "sarif": sarif.render,
}
