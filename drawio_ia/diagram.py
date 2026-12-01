"""Diagram model and draw.io (mxGraph) XML serialization.

The writer uses only the standard library: labels are escaped by
``xml.etree.ElementTree`` and the output is deterministic (ids assigned
by the diagram, UTF-8, LF line endings).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from .styles import EDGE, VERTEX, Style

_VERTEX_STYLE = VERTEX.to_string()
_EDGE_STYLE = EDGE.to_string()


def _normalize_style(style: str | Style) -> str:
    if isinstance(style, Style):
        return style.to_string()
    return Style(style).to_string()


@dataclass
class Node:
    """A box on the canvas."""

    label: str
    x: int = 40
    y: int = 40
    width: int = 120
    height: int = 60
    style: str = _VERTEX_STYLE
    id: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.style, Style):
            self.style = self.style.to_string()


@dataclass
class Edge:
    """A directed connection between two nodes."""

    source: str
    target: str
    label: str = ""
    style: str = _EDGE_STYLE
    id: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.style, Style):
            self.style = self.style.to_string()


class Diagram:
    """An in-memory draw.io diagram.

    Node and edge ids are assigned by the diagram (``n1``, ``n2``, ``e1``...)
    so the generated XML is deterministic.
    """

    def __init__(self, name: str = "Page-1") -> None:
        self.name = name
        self.nodes: list[Node] = []
        self.edges: list[Edge] = []

    def add_node(
        self,
        label: str,
        *,
        x: int = 40,
        y: int = 40,
        width: int = 120,
        height: int = 60,
        style: str | Style = VERTEX,
    ) -> Node:
        node = Node(
            label=label,
            x=x,
            y=y,
            width=width,
            height=height,
            style=_normalize_style(style),
            id=f"n{len(self.nodes) + 1}",
        )
        self.nodes.append(node)
        return node

    def add_edge(
        self,
        source: Node | str,
        target: Node | str,
        label: str = "",
        *,
        style: str | Style = EDGE,
    ) -> Edge:
        edge = Edge(
            source=self._id(source),
            target=self._id(target),
            label=label,
            style=_normalize_style(style),
            id=f"e{len(self.edges) + 1}",
        )
        self.edges.append(edge)
        return edge

    def _id(self, ref: Node | str) -> str:
        if isinstance(ref, Node):
            if not any(node is ref for node in self.nodes):
                raise KeyError(f"node does not belong to this diagram: {ref!r}")
            return ref.id
        if not any(node.id == ref for node in self.nodes):
            raise KeyError(f"unknown node id: {ref!r}")
        return ref

    def to_xml(self) -> ET.Element:
        """Build the ``<mxfile>`` tree for this diagram."""
        mxfile = ET.Element("mxfile", {"host": "drawio-ia"})
        diagram = ET.SubElement(mxfile, "diagram", {"id": "d1", "name": self.name})
        model = ET.SubElement(
            diagram,
            "mxGraphModel",
            {
                "dx": "800",
                "dy": "600",
                "grid": "1",
                "gridSize": "10",
                "page": "1",
                "pageWidth": "850",
                "pageHeight": "1100",
            },
        )
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", {"id": "0"})
        ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})
        for node in self.nodes:
            cell = ET.SubElement(
                root,
                "mxCell",
                {
                    "id": node.id,
                    "value": node.label,
                    "style": node.style,
                    "vertex": "1",
                    "parent": "1",
                },
            )
            ET.SubElement(
                cell,
                "mxGeometry",
                {
                    "x": str(node.x),
                    "y": str(node.y),
                    "width": str(node.width),
                    "height": str(node.height),
                    "as": "geometry",
                },
            )
        for edge in self.edges:
            cell = ET.SubElement(
                root,
                "mxCell",
                {
                    "id": edge.id,
                    "value": edge.label,
                    "style": edge.style,
                    "edge": "1",
                    "parent": "1",
                    "source": edge.source,
                    "target": edge.target,
                },
            )
            ET.SubElement(
                cell,
                "mxGeometry",
                {"relative": "1", "as": "geometry"},
            )
        return mxfile

    def to_string(self) -> str:
        """Serialize the diagram as pretty-printed XML text."""
        root = self.to_xml()
        ET.indent(root, space="  ")
        return ET.tostring(root, encoding="unicode")

    def save(self, path: str | Path) -> Path:
        """Write the diagram to a ``.drawio`` file (UTF-8, LF)."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_string() + "\n", encoding="utf-8", newline="\n")
        return path
