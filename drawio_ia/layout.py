"""Grid snapping and relative node layout helpers (stdlib only)."""

from __future__ import annotations

import math
from collections.abc import Sequence
from itertools import pairwise
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from .diagram import Node

AlignEdge = Literal["left", "right", "top", "bottom", "center_x", "center_y"]
Axis = Literal["x", "y"]
Direction = Literal["down", "right", "up", "left"]
CrossAlign = Literal["start", "center", "end"]

_VALID_ALIGN_EDGES: frozenset[str] = frozenset(
    {"left", "right", "top", "bottom", "center_x", "center_y"}
)
_VALID_AXES: frozenset[str] = frozenset({"x", "y"})
_VALID_DIRECTIONS: frozenset[str] = frozenset({"down", "right", "up", "left"})
_CROSS_MAP: dict[tuple[str, str], AlignEdge] = {
    ("down", "start"): "left",
    ("down", "center"): "center_x",
    ("down", "end"): "right",
    ("up", "start"): "left",
    ("up", "center"): "center_x",
    ("up", "end"): "right",
    ("right", "start"): "top",
    ("right", "center"): "center_y",
    ("right", "end"): "bottom",
    ("left", "start"): "top",
    ("left", "center"): "center_y",
    ("left", "end"): "bottom",
}


def snap(value: float, grid_size: int = 10) -> int:
    """Round ``value`` to the nearest multiple of ``grid_size`` (half-up)."""
    if grid_size <= 0:
        raise ValueError(f"grid_size must be positive: {grid_size!r}")
    return math.floor(value / grid_size + 0.5) * grid_size


def snap_node(node: Node, grid_size: int = 10, *, snap_size: bool = False) -> Node:
    """Snap a node's position (and optionally size) to ``grid_size``."""
    node.x = snap(node.x, grid_size)
    node.y = snap(node.y, grid_size)
    if snap_size:
        node.width = max(grid_size, snap(node.width, grid_size))
        node.height = max(grid_size, snap(node.height, grid_size))
    return node


def align(nodes: Sequence[Node], edge: AlignEdge) -> None:
    """Align ``nodes`` along ``edge``, anchored to the first node."""
    if edge not in _VALID_ALIGN_EDGES:
        raise ValueError(f"invalid align edge: {edge!r}")
    if len(nodes) < 2:
        return
    ref = nodes[0]
    if edge == "left":
        for node in nodes[1:]:
            node.x = ref.x
    elif edge == "right":
        right = ref.x + ref.width
        for node in nodes[1:]:
            node.x = right - node.width
    elif edge == "center_x":
        cx = ref.x + ref.width // 2
        for node in nodes[1:]:
            node.x = cx - node.width // 2
    elif edge == "top":
        for node in nodes[1:]:
            node.y = ref.y
    elif edge == "bottom":
        bottom = ref.y + ref.height
        for node in nodes[1:]:
            node.y = bottom - node.height
    else:
        cy = ref.y + ref.height // 2
        for node in nodes[1:]:
            node.y = cy - node.height // 2


def distribute(
    nodes: Sequence[Node],
    axis: Axis = "x",
    *,
    gap: int | None = None,
) -> None:
    """Distribute ``nodes`` along ``axis`` with equal spacing or a fixed ``gap``."""
    if axis not in _VALID_AXES:
        raise ValueError(f"invalid axis: {axis!r}")
    if len(nodes) < 2:
        return

    if gap is not None:
        cursor = (nodes[0].x + nodes[0].width) if axis == "x" else (nodes[0].y + nodes[0].height)
        for node in nodes[1:]:
            if axis == "x":
                node.x = cursor + gap
                cursor = node.x + node.width
            else:
                node.y = cursor + gap
                cursor = node.y + node.height
        return

    if len(nodes) < 3:
        return

    first, last = nodes[0], nodes[-1]
    if axis == "x":
        span_start = first.x + first.width
        span_end = last.x
        inner_size = sum(n.width for n in nodes[1:-1])
        spacing = (span_end - span_start - inner_size) / (len(nodes) - 1)
        pos = span_start + spacing
        for node in nodes[1:-1]:
            node.x = round(pos)
            pos += node.width + spacing
    else:
        span_start = first.y + first.height
        span_end = last.y
        inner_size = sum(n.height for n in nodes[1:-1])
        spacing = (span_end - span_start - inner_size) / (len(nodes) - 1)
        pos = span_start + spacing
        for node in nodes[1:-1]:
            node.y = round(pos)
            pos += node.height + spacing


def stack(
    nodes: Sequence[Node],
    direction: Direction = "down",
    *,
    gap: int = 40,
    align_cross: CrossAlign | None = "start",
) -> None:
    """Place ``nodes`` sequentially along ``direction`` with fixed ``gap``."""
    if direction not in _VALID_DIRECTIONS:
        raise ValueError(f"invalid direction: {direction!r}")
    if align_cross is not None and (direction, align_cross) not in _CROSS_MAP:
        raise ValueError(f"invalid align_cross: {align_cross!r}")
    if len(nodes) < 2:
        return

    for prev, node in pairwise(nodes):
        if direction == "down":
            node.y = prev.y + prev.height + gap
        elif direction == "up":
            node.y = prev.y - node.height - gap
        elif direction == "right":
            node.x = prev.x + prev.width + gap
        else:
            node.x = prev.x - node.width - gap

    if align_cross is not None:
        align(nodes, _CROSS_MAP[(direction, align_cross)])


__all__ = [
    "AlignEdge",
    "Axis",
    "CrossAlign",
    "Direction",
    "align",
    "distribute",
    "snap",
    "snap_node",
    "stack",
]
