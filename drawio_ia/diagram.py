"""Diagram model and draw.io (mxGraph) XML serialization.

The writer uses only the standard library: labels are escaped by
``xml.etree.ElementTree`` and the output is deterministic (ids assigned
by the diagram, UTF-8, LF line endings).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .integrity import Issue, validate_diagram
from .layout import snap, snap_node
from .styles import CONTAINER, EDGE, GROUP, VERTEX, Style

_VERTEX_STYLE = VERTEX.to_string()
_EDGE_STYLE = EDGE.to_string()
_GROUP_STYLE = GROUP.to_string()
_CONTAINER_STYLE = CONTAINER.to_string()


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
    parent: str = "1"

    def __post_init__(self) -> None:
        if isinstance(self.style, Style):
            self.style = self.style.to_string()


@dataclass
class Group:
    """A container grouping nodes or nested groups."""

    label: str = ""
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0
    style: str = _GROUP_STYLE
    id: str = ""
    parent: str = "1"
    connectable: bool = False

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

    Node, group, and edge ids are assigned by the diagram (``n1``, ``g1``,
    ``e1``...) so the generated XML is deterministic.
    """

    def __init__(self, name: str = "Page-1", *, grid_size: int = 10) -> None:
        if grid_size <= 0:
            raise ValueError(f"grid_size must be positive: {grid_size!r}")
        self.name = name
        self.grid_size = grid_size
        self.groups: list[Group] = []
        self.nodes: list[Node] = []
        self.edges: list[Edge] = []

    def _parent_id(self, parent: Group | str) -> str:
        if isinstance(parent, Group):
            if not any(group is parent for group in self.groups):
                raise KeyError(f"group does not belong to this diagram: {parent!r}")
            return parent.id
        if parent == "1" or any(group.id == parent for group in self.groups):
            return parent
        raise KeyError(f"unknown parent id: {parent!r}")

    def add_node(
        self,
        label: str,
        *,
        x: int = 40,
        y: int = 40,
        width: int = 120,
        height: int = 60,
        style: str | Style = VERTEX,
        parent: Group | str = "1",
    ) -> Node:
        node = Node(
            label=label,
            x=x,
            y=y,
            width=width,
            height=height,
            style=_normalize_style(style),
            id=f"n{len(self.nodes) + 1}",
            parent=self._parent_id(parent),
        )
        self.nodes.append(node)
        return node

    def add_group(
        self,
        label: str = "",
        members: Sequence[Node | Group] = (),
        *,
        x: int | None = None,
        y: int | None = None,
        width: int | None = None,
        height: int | None = None,
        padding: int = 20,
        style: str | Style | None = None,
        parent: Group | str | None = None,
        connectable: bool = False,
    ) -> Group:
        """Create a group or titled swimlane container.

        When ``members`` is provided, the bounding box is computed
        automatically around them (accounting for ``padding`` and any
        swimlane ``startSize`` header) and each member is reparented with
        group-relative coordinates.
        """
        if padding < 0:
            raise ValueError(f"padding must be non-negative: {padding!r}")

        resolved_style: str | Style = (
            style if style is not None else (CONTAINER if label else GROUP)
        )
        norm_style = _normalize_style(resolved_style)
        parsed_style = Style(norm_style)
        top_extra = 0
        if "swimlane" in parsed_style:
            raw_start = parsed_style.get("startSize")
            top_extra = int(raw_start) if raw_start and raw_start.isdigit() else 30

        if members:
            unique_members: list[Node | Group] = []
            seen_obj_ids: set[int] = set()
            for member in members:
                if isinstance(member, Node):
                    if not any(node is member for node in self.nodes):
                        raise KeyError(
                            f"node does not belong to this diagram: {member!r}"
                        )
                elif not any(group is member for group in self.groups):
                    raise KeyError(
                        f"group does not belong to this diagram: {member!r}"
                    )
                obj_id = id(member)
                if obj_id not in seen_obj_ids:
                    seen_obj_ids.add(obj_id)
                    unique_members.append(member)

            member_parents = {m.parent for m in unique_members}
            if len(member_parents) > 1:
                raise ValueError("all grouped members must share the same parent")
            shared_parent = next(iter(member_parents))
            if parent is not None:
                group_parent = self._parent_id(parent)
                if group_parent != shared_parent:
                    raise ValueError(
                        "explicit parent does not match members' parent"
                    )
            else:
                group_parent = shared_parent

            min_x = min(m.x for m in unique_members)
            min_y = min(m.y for m in unique_members)
            max_x = max(m.x + m.width for m in unique_members)
            max_y = max(m.y + m.height for m in unique_members)
            gx = (min_x - padding) if x is None else x
            gy = (min_y - padding - top_extra) if y is None else y
            gw = ((max_x - min_x) + 2 * padding) if width is None else width
            gh = (
                ((max_y - min_y) + 2 * padding + top_extra)
                if height is None
                else height
            )

            group = Group(
                label=label,
                x=gx,
                y=gy,
                width=gw,
                height=gh,
                style=norm_style,
                id=f"g{len(self.groups) + 1}",
                parent=group_parent,
                connectable=connectable,
            )
            self.groups.append(group)
            for member in unique_members:
                member.parent = group.id
                member.x -= gx
                member.y -= gy
            return group

        group_parent = "1" if parent is None else self._parent_id(parent)
        group = Group(
            label=label,
            x=40 if x is None else x,
            y=40 if y is None else y,
            width=240 if width is None else width,
            height=160 if height is None else height,
            style=norm_style,
            id=f"g{len(self.groups) + 1}",
            parent=group_parent,
            connectable=connectable,
        )
        self.groups.append(group)
        return group

    def add_edge(
        self,
        source: Node | Group | str,
        target: Node | Group | str,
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

    def _id(self, ref: Node | Group | str) -> str:
        if isinstance(ref, Node):
            if not any(node is ref for node in self.nodes):
                raise KeyError(f"node does not belong to this diagram: {ref!r}")
            return ref.id
        if isinstance(ref, Group):
            if not any(group is ref for group in self.groups):
                raise KeyError(f"group does not belong to this diagram: {ref!r}")
            return ref.id
        if any(node.id == ref for node in self.nodes) or any(
            group.id == ref for group in self.groups
        ):
            return ref
        raise KeyError(f"unknown node id: {ref!r}")

    def snap_to_grid(
        self,
        grid_size: int | None = None,
        *,
        snap_size: bool = False,
    ) -> None:
        """Snap all nodes and groups in this diagram to ``grid_size``."""
        size = self.grid_size if grid_size is None else grid_size
        if size <= 0:
            raise ValueError(f"grid_size must be positive: {size!r}")
        for node in self.nodes:
            snap_node(node, size, snap_size=snap_size)
        for group in self.groups:
            group.x = snap(group.x, size)
            group.y = snap(group.y, size)
            if snap_size:
                group.width = max(size, snap(group.width, size))
                group.height = max(size, snap(group.height, size))

    def validate(
        self,
        *,
        check_orphans: bool = True,
        check_self_loops: bool = True,
        check_cycles: bool = False,
    ) -> list[Issue]:
        """Run graph integrity and structural checks on this diagram."""
        return validate_diagram(
            self,
            check_orphans=check_orphans,
            check_self_loops=check_self_loops,
            check_cycles=check_cycles,
        )

    def _ordered_groups(self) -> list[Group]:
        """Return groups in topological parent-before-child order."""
        if len(self.groups) <= 1:
            return list(self.groups)
        group_ids = {group.id for group in self.groups}
        ordered: list[Group] = []
        emitted: set[str] = set()
        remaining = list(self.groups)
        while remaining:
            progressed = False
            next_remaining: list[Group] = []
            for group in remaining:
                if group.parent not in group_ids or group.parent in emitted:
                    ordered.append(group)
                    emitted.add(group.id)
                    progressed = True
                else:
                    next_remaining.append(group)
            if not progressed:
                # Cycle or unresolved parent: append rest in order to terminate.
                ordered.extend(next_remaining)
                break
            remaining = next_remaining
        return ordered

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
                "gridSize": str(self.grid_size),
                "page": "1",
                "pageWidth": "850",
                "pageHeight": "1100",
            },
        )
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", {"id": "0"})
        ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})
        for group in self._ordered_groups():
            attrs: dict[str, str] = {
                "id": group.id,
                "value": group.label,
                "style": group.style,
                "vertex": "1",
                "parent": group.parent,
            }
            if not group.connectable:
                attrs["connectable"] = "0"
            cell = ET.SubElement(root, "mxCell", attrs)
            ET.SubElement(
                cell,
                "mxGeometry",
                {
                    "x": str(group.x),
                    "y": str(group.y),
                    "width": str(group.width),
                    "height": str(group.height),
                    "as": "geometry",
                },
            )
        for node in self.nodes:
            cell = ET.SubElement(
                root,
                "mxCell",
                {
                    "id": node.id,
                    "value": node.label,
                    "style": node.style,
                    "vertex": "1",
                    "parent": node.parent,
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
