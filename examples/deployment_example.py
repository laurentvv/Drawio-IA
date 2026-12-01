"""Build the deployment example shipped in ``examples/deployment.drawio``.

Run from the repository root:

    uv run python examples/deployment_example.py
"""

from __future__ import annotations

from drawio_ia import Diagram
from drawio_ia.styles import (
    BLUE,
    DASHED_EDGE,
    DB_CYLINDER,
    EDGE,
    ELLIPSE,
    ORANGE,
    RED,
    YELLOW,
)


def build() -> Diagram:
    """A small web deployment view drawn with the public API only."""
    diagram = Diagram(name="Deployment")
    users = diagram.add_node("Users", x=40, y=170, width=130, height=60, style=ELLIPSE)
    cdn = diagram.add_node("CDN", x=230, y=170, width=140, height=60, style=ORANGE)
    lb = diagram.add_node("Load balancer", x=430, y=170, width=150, height=60, style=ORANGE)
    web1 = diagram.add_node("Web server 01", x=640, y=90, width=150, height=60, style=BLUE)
    web2 = diagram.add_node("Web server 02", x=640, y=250, width=150, height=60, style=BLUE)
    api = diagram.add_node("API server", x=850, y=170, width=150, height=60, style=BLUE)
    cache = diagram.add_node("Cache (Redis)", x=1060, y=90, width=150, height=60, style=RED)
    db = diagram.add_node("PostgreSQL", x=1060, y=250, width=150, height=80, style=DB_CYLINDER)
    mon = diagram.add_node("Monitoring", x=850, y=330, width=150, height=60, style=YELLOW)

    # Pin entry/exit points where several edges share a node side so the
    # orthogonal router distributes the connections instead of stacking them.
    diagram.add_edge(users, cdn, "https")
    diagram.add_edge(cdn, lb)
    diagram.add_edge(lb, web1, style=EDGE.with_(exitX=1, exitY=0.5, entryX=0.5, entryY=1))
    diagram.add_edge(lb, web2, style=EDGE.with_(exitX=1, exitY=0.5, entryX=0.5, entryY=0))
    diagram.add_edge(web1, api, "rest", style=EDGE.with_(exitX=1, exitY=0.5, entryX=0, entryY=0.25))
    diagram.add_edge(web2, api, "rest", style=EDGE.with_(exitX=1, exitY=0.5, entryX=0, entryY=0.75))
    diagram.add_edge(api, cache, style=EDGE.with_(exitX=1, exitY=0.25, entryX=0.5, entryY=1))
    diagram.add_edge(api, db, "sql", style=EDGE.with_(exitX=1, exitY=0.75, entryX=0.5, entryY=0))
    diagram.add_edge(
        api,
        mon,
        "metrics",
        style=DASHED_EDGE.with_(exitX=0.5, exitY=1, entryX=0.5, entryY=0),
    )
    return diagram


if __name__ == "__main__":
    path = build().save("examples/deployment.drawio")
    print(f"wrote {path}")
