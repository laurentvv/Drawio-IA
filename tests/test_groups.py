"""Tests for Group and swimlane container support."""

from __future__ import annotations

import unittest

from drawio_ia import Diagram, Group
from drawio_ia.styles import BLUE, CONTAINER, GROUP, Style


class GroupsTest(unittest.TestCase):
    def test_top_down_empty_group_and_child_node(self) -> None:
        diagram = Diagram()
        grp = diagram.add_group(x=100, y=100, width=300, height=200)
        child = diagram.add_node("Worker", x=20, y=30, style=BLUE, parent=grp)
        other = diagram.add_node("External", x=500, y=100)
        diagram.add_edge(other, child)

        self.assertEqual(grp.id, "g1")
        self.assertEqual(grp.parent, "1")
        self.assertEqual(grp.style, GROUP.to_string())
        self.assertFalse(grp.connectable)
        self.assertEqual(child.parent, "g1")
        self.assertEqual((child.x, child.y), (20, 30))

        root = diagram.to_xml()
        cells = root.findall(".//mxCell")
        ids = [c.get("id") for c in cells]
        self.assertLess(ids.index("g1"), ids.index("n1"))
        g_cell = next(c for c in cells if c.get("id") == "g1")
        self.assertEqual(g_cell.get("connectable"), "0")
        self.assertEqual(g_cell.get("parent"), "1")
        n_cell = next(c for c in cells if c.get("id") == "n1")
        self.assertEqual(n_cell.get("parent"), "g1")

    def test_bottom_up_swimlane_computes_bbox_and_relative_coords(self) -> None:
        diagram = Diagram()
        w1 = diagram.add_node("Web 01", x=100, y=100, width=120, height=60)
        w2 = diagram.add_node("Web 02", x=260, y=140, width=120, height=60)
        grp = diagram.add_group("Web Tier", [w1, w2], padding=20)

        # startSize=30 for CONTAINER swimlane header
        self.assertEqual(grp.style, CONTAINER.to_string())
        self.assertEqual(grp.x, 80)
        self.assertEqual(grp.y, 50)
        self.assertEqual(grp.width, 320)
        self.assertEqual(grp.height, 170)
        self.assertEqual((w1.parent, w1.x, w1.y), ("g1", 20, 50))
        self.assertEqual((w2.parent, w2.x, w2.y), ("g1", 180, 90))

    def test_invisible_group_no_swimlane_header_offset(self) -> None:
        diagram = Diagram()
        a = diagram.add_node("A", x=100, y=100, width=100, height=50)
        b = diagram.add_node("B", x=220, y=100, width=100, height=50)
        grp = diagram.add_group(members=[a, b], padding=10)

        self.assertEqual(grp.style, GROUP.to_string())
        self.assertEqual((grp.x, grp.y, grp.width, grp.height), (90, 90, 240, 70))
        self.assertEqual((a.x, a.y), (10, 10))
        self.assertEqual((b.x, b.y), (130, 10))

    def test_nested_groups_topological_emission_order(self) -> None:
        diagram = Diagram()
        inner_node = diagram.add_node("Pod", x=120, y=140, width=100, height=50)
        inner = diagram.add_group("Subnet", [inner_node], padding=20)
        outer = diagram.add_group("VPC", [inner], padding=20)

        # Reverse self.groups order to verify topological sorting in to_xml()
        diagram.groups.reverse()
        root = diagram.to_xml()
        ids = [c.get("id") for c in root.findall(".//mxCell")]
        self.assertLess(ids.index(outer.id), ids.index(inner.id))
        self.assertLess(ids.index(inner.id), ids.index(inner_node.id))
        self.assertEqual(inner.parent, outer.id)
        self.assertEqual(inner_node.parent, inner.id)

        # Edges can also target a Group by reference or string id.
        edge = diagram.add_edge(outer, inner.id, "contains")
        self.assertEqual((edge.source, edge.target), (outer.id, inner.id))

    def test_group_errors_and_connectable_flag(self) -> None:
        d1 = Diagram()
        d2 = Diagram()
        n1 = d1.add_node("N1", x=40, y=40)
        n2 = d1.add_node("N2", x=200, y=40)
        foreign_node = d2.add_node("Foreign")
        foreign_group = d2.add_group("ForeignGrp")

        with self.assertRaises(KeyError):
            d1.add_group("Bad", [foreign_node])
        with self.assertRaises(KeyError):
            d1.add_group("Bad", [foreign_group])
        with self.assertRaises(KeyError):
            d1.add_node("Bad", parent=foreign_group)
        with self.assertRaises(KeyError):
            d1.add_node("Bad", parent="g99")
        with self.assertRaises(ValueError):
            d1.add_group("Bad", [n1], padding=-1)

        grp = d1.add_group("G1", [n1], connectable=True)
        # Mixed parents
        with self.assertRaises(ValueError):
            d1.add_group("Mixed", [n1, n2])
        # Explicit parent mismatch
        with self.assertRaises(ValueError):
            d1.add_group("Mismatch", [n2], parent=grp)

        # Explicit parent matching members' parent works + duplicate member ignored
        nested = d1.add_group("Nested", [n1, n1], parent=grp.id)
        self.assertEqual(nested.parent, grp.id)

        # connectable=True omits connectable="0" in XML
        root = d1.to_xml()
        g1_el = next(c for c in root.findall(".//mxCell") if c.get("id") == grp.id)
        self.assertIsNone(g1_el.get("connectable"))

        # Direct Group(style=Style) normalization
        direct = Group("Direct", style=Style("swimlane;swimlane;"))  # type: ignore[arg-type]
        self.assertEqual(direct.style, "swimlane;")


if __name__ == "__main__":
    unittest.main()
