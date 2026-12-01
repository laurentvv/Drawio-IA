"""drawio-ia: generate draw.io (.drawio) diagrams from Python."""

from . import styles
from .diagram import Diagram, Edge, Node
from .styles import Style, format_style, parse_style

__all__ = [
    "Diagram",
    "Edge",
    "Node",
    "Style",
    "format_style",
    "parse_style",
    "styles",
]
__version__ = "0.1.0"
