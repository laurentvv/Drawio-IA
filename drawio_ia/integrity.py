"""Graph integrity checks for Diagram models (stdlib only)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .diagram import Diagram

_RESERVED_IDS: frozenset[str] = frozenset({"0", "1"})


@dataclass(frozen=True)
class Issue:
    """A structural or graph-integrity issue detected in a ``Diagram``."""

    code: str
    message: str
    cell_id: str | None = None


def validate_diagram(
    diagram: Diagram,
    *,
    check_orphans: bool = True,
    check_self_loops: bool = True,
    check_cycles: bool = False,
) -> list[Issue]:
    """Validate structural integrity and graph consistency of ``diagram``."""
    issues: list[Issue] = []

    # 1. Duplicate, empty, or reserved cell IDs.
    seen_ids: set[str] = set()
    for kind, cells in (
        ("group", diagram.groups),
        ("node", diagram.nodes),
        ("edge", diagram.edges),
    ):
        for cell in cells:
            cid = cell.id
            if not cid:
                issues.append(
                    Issue("duplicate_id", f"{kind} has an empty id", cell_id=None)
                )
            elif cid in _RESERVED_IDS:
                issues.append(
                    Issue(
                        "duplicate_id",
                        f"{kind} uses reserved id {cid!r}",
                        cell_id=cid,
                    )
                )
            elif cid in seen_ids:
                issues.append(
                    Issue(
                        "duplicate_id",
                        f"duplicate cell id {cid!r}",
                        cell_id=cid,
                    )
                )
            if cid:
                seen_ids.add(cid)

    # 2. Parent references and group parent chains.
    group_by_id = {g.id: g for g in diagram.groups if g.id}
    valid_parents = {"1"} | set(group_by_id)
    for group in diagram.groups:
        if group.parent not in valid_parents:
            issues.append(
                Issue(
                    "missing_parent",
                    f"group {group.id!r} references unknown parent {group.parent!r}",
                    cell_id=group.id or None,
                )
            )
            continue
        if group.id:
            visited: set[str] = {group.id}
            cur = group.parent
            while cur in group_by_id:
                if cur in visited:
                    issues.append(
                        Issue(
                            "missing_parent",
                            f"group {group.id!r} has a cyclic parent chain",
                            cell_id=group.id,
                        )
                    )
                    break
                visited.add(cur)
                cur = group_by_id[cur].parent

    for node in diagram.nodes:
        if node.parent not in valid_parents:
            issues.append(
                Issue(
                    "missing_parent",
                    f"node {node.id!r} references unknown parent {node.parent!r}",
                    cell_id=node.id or None,
                )
            )

    # 3. Edge endpoints.
    ordered_vertices: list[str] = []
    seen_vertices: set[str] = set()
    for gid in group_by_id:
        if gid not in seen_vertices:
            seen_vertices.add(gid)
            ordered_vertices.append(gid)
    for node in diagram.nodes:
        if node.id and node.id not in seen_vertices:
            seen_vertices.add(node.id)
            ordered_vertices.append(node.id)

    for edge in diagram.edges:
        if edge.source not in seen_vertices:
            issues.append(
                Issue(
                    "missing_endpoint",
                    f"edge {edge.id!r} references unknown source {edge.source!r}",
                    cell_id=edge.id or None,
                )
            )
        if edge.target not in seen_vertices:
            issues.append(
                Issue(
                    "missing_endpoint",
                    f"edge {edge.id!r} references unknown target {edge.target!r}",
                    cell_id=edge.id or None,
                )
            )

    # 4. Self-loops.
    if check_self_loops:
        for edge in diagram.edges:
            if edge.source == edge.target:
                issues.append(
                    Issue(
                        "self_loop",
                        f"edge {edge.id!r} is a self-loop on {edge.source!r}",
                        cell_id=edge.id or None,
                    )
                )

    # 5. Orphan nodes.
    if check_orphans:
        connected = {edge.source for edge in diagram.edges} | {
            edge.target for edge in diagram.edges
        }
        for node in diagram.nodes:
            if node.id not in connected:
                issues.append(
                    Issue(
                        "orphan_node",
                        f"node {node.id!r} ({node.label!r}) has no incident edges",
                        cell_id=node.id or None,
                    )
                )

    # 6. Optional directed cycle detection (deterministic 3-color DFS).
    if check_cycles:
        adj: dict[str, list[str]] = {vid: [] for vid in ordered_vertices}
        for edge in diagram.edges:
            if edge.source in adj and edge.target in seen_vertices:
                adj[edge.source].append(edge.target)

        state: dict[str, int] = {}
        path: list[str] = []

        def dfs(u: str) -> None:
            state[u] = 1
            path.append(u)
            for v in adj[u]:
                v_state = state.get(v, 0)
                if v_state == 1:
                    cycle = [*path[path.index(v) :], v]
                    issues.append(
                        Issue(
                            "cycle",
                            f"directed cycle detected: {' -> '.join(cycle)}",
                            cell_id=v,
                        )
                    )
                elif v_state == 0:
                    dfs(v)
            path.pop()
            state[u] = 2

        for vid in ordered_vertices:
            if state.get(vid, 0) == 0:
                dfs(vid)

    return issues


__all__ = ["Issue", "validate_diagram"]
