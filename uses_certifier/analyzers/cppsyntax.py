# uses-cert: stamp-file GOLD 897B-4063-3A36-FB1B
"""C++ syntax trees built with tree-sitter.

This is the only module of the project that imports tree_sitter. The
rest of the project works with the Syntax objects and the helper
functions defined here.
"""
import re
from dataclasses import dataclass
from typing import Iterator

import tree_sitter_cpp
from tree_sitter import Language, Node, Parser

from ..constants import ATTRIBUTE_MACROS, CPP_TEMPLATE_NODE

ERROR_NODE_TYPE = "ERROR"
MISSING_PREFIX = "MISSING"
SHORT_TEXT_WORDS = 2

LANGUAGE = Language(tree_sitter_cpp.language())
PARSER = Parser(LANGUAGE)
ATTRIBUTE_PATTERN = re.compile(
    r"\b(?:" + "|".join(ATTRIBUTE_MACROS) + r")\b"
)


# uses-cert: stamp GOLD 74FF-621E-38A3-50A1
@dataclass(frozen=True)
class Syntax:
    """A parsed C++ source: its root node and its syntax errors.

    Each error is a tuple (line, text), where line counts from 1 and
    text is a short label of the offending node.
    """

    root: Node
    errors: list[tuple[int, str]]


# uses-cert: stamp GOLD 810E-753A-041C-C6D8
def parse(text: str) -> Syntax:
    """Parse C++ source text and collect its syntax errors."""
    source = _blank_attribute_macros(text).encode("utf-8")
    root = PARSER.parse(source).root_node
    errors = [
        (node.start_point.row + 1, _describe(node, source))
        for node in walk(root)
        if _is_error(node)
    ]
    return Syntax(root=root, errors=errors)


# uses-cert: stamp GOLD 8ED8-00A1-8FD7-A0EB
def _blank_attribute_macros(text: str) -> str:
    """Replace ESP-IDF attribute macros with spaces of the same length.

    Blanking keeps every line and column unchanged, so the error
    positions still match the original source.
    """
    return ATTRIBUTE_PATTERN.sub(lambda match: " " * len(match.group()), text)


# uses-cert: stamp GOLD E661-579E-CBF7-CB7D
def parse_error_count(text: str) -> int:
    """Return how many ERROR or MISSING nodes the C++ source contains."""
    return len(parse(text).errors)


# uses-cert: stamp GOLD 9B14-231F-2CBB-70E7
def walk(node: Node) -> Iterator[Node]:
    """Yield the node and all its descendants, depth first, iteratively."""
    stack = [node]
    while stack:
        current = stack.pop()
        yield current
        stack.extend(reversed(current.children))


# uses-cert: stamp GOLD 4409-2EC8-2E78-1743
def node_text(node: Node, source_bytes: bytes) -> str:
    """Return the source text covered by a syntax node."""
    return source_bytes[node.start_byte:node.end_byte].decode("utf-8")


# uses-cert: stamp GOLD 395B-11AA-C4DE-A1A0
def declaration_start_row(node: Node) -> int:
    """Line (from 1) where a class starts: the template declaring it, when
    there is one, otherwise the class itself."""
    while node.parent is not None and node.parent.type == CPP_TEMPLATE_NODE:
        node = node.parent
    return node.start_point.row + 1


# uses-cert: stamp GOLD 8211-5612-8DC4-2457
def _is_error(node: Node) -> bool:
    """Tell whether a node is a parse error or a missing token."""
    return node.type == ERROR_NODE_TYPE or node.is_missing


# uses-cert: stamp GOLD 98AA-9E28-1F15-6A35
def _describe(node: Node, source: bytes) -> str:
    """Return a short label for an error node."""
    if node.is_missing:
        return f"{MISSING_PREFIX} {node.type}"
    words = node_text(node, source).split()[:SHORT_TEXT_WORDS]
    return " ".join(words) or ERROR_NODE_TYPE
