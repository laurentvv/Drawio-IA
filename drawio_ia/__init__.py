"""drawio-ia: generate draw.io (.drawio) diagrams from Python."""

from . import integrity, layout, styles
from .diagram import Diagram, Edge, Group, Node
from .integrity import Issue, validate_diagram
from .layout import align, distribute, snap, snap_node, stack
from .styles import Style, format_style, parse_style

__all__ = [
    "Diagram",
    "Edge",
    "Group",
    "Issue",
    "Node",
    "Style",
    "align",
    "distribute",
    "format_style",
    "integrity",
    "layout",
    "parse_style",
    "snap",
    "snap_node",
    "stack",
    "styles",
    "validate_diagram",
]
__version__ = "0.1.0"
