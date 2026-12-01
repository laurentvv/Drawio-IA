"""Tests for grid snapping and layout helpers."""

from __future__ import annotations

import unittest

from drawio_ia import Diagram, align, distribute, snap, snap_node, stack


class LayoutTest(unittest.TestCase):
    def test_snap_and_snap_node(self) -> None:
        self.assertEqual(snap(5, 10), 10)
        self.assertEqual(snap(14, 10), 10)
        self.assertEqual(snap(15, 10), 20)
        self.assertEqual(snap(25, 10), 30)
        self.assertEqual(snap(-5, 10), 0)
        self.assertEqual(snap(-6, 10), -10)

        with self.assertRaises(ValueError):
            snap(10, 0)

        diagram = Diagram(grid_size=20)
        node = diagram.add_node("Box", x=13, y=29, width=5, height=34)
        snap_node(node, 20, snap_size=True)
        self.assertEqual((node.x, node.y, node.width, node.height), (20, 20, 20, 40))

    def test_diagram_grid_size_and_snap_to_grid(self) -> None:
        with self.assertRaises(ValueError):
            Diagram(grid_size=0)

        diagram = Diagram(grid_size=20)
        grp = diagram.add_group("Tier", x=14, y=29, width=15, height=15)
        n1 = diagram.add_node("N1", x=11, y=31, parent=grp)
        diagram.snap_to_grid(snap_size=True)
        self.assertEqual((grp.x, grp.y, grp.width, grp.height), (20, 20, 20, 20))
        self.assertEqual((n1.x, n1.y), (20, 40))

        with self.assertRaises(ValueError):
            diagram.snap_to_grid(0)

        root = diagram.to_xml()
        model = root.find(".//mxGraphModel")
        assert model is not None
        self.assertEqual(model.get("gridSize"), "20")

    def test_align_all_edges(self) -> None:
        d = Diagram()
        a = d.add_node("A", x=100, y=100, width=100, height=60)
        b = d.add_node("B", x=250, y=180, width=140, height=80)

        align([a], "left")  # < 2 nodes no-op
        self.assertEqual(a.x, 100)

        align([a, b], "left")
        self.assertEqual(b.x, 100)
        align([a, b], "right")
        self.assertEqual(b.x, 60)
        align([a, b], "center_x")
        self.assertEqual(b.x, 80)
        align([a, b], "top")
        self.assertEqual(b.y, 100)
        align([a, b], "bottom")
        self.assertEqual(b.y, 80)
        align([a, b], "center_y")
        self.assertEqual(b.y, 90)

        with self.assertRaises(ValueError):
            align([a, b], "diagonal")  # type: ignore[arg-type]

    def test_distribute_x_and_y(self) -> None:
        d = Diagram()
        n1 = d.add_node("1", x=0, y=0, width=100, height=40)
        n2 = d.add_node("2", x=10, y=10, width=100, height=40)
        n3 = d.add_node("3", x=400, y=340, width=100, height=40)

        distribute([n1], axis="x")
        distribute([n1, n3], axis="x")  # < 3 with gap=None is no-op
        self.assertEqual(n3.x, 400)

        # Equal spacing along x: gap = (400 - 100 - 100) / 2 = 100 -> n2.x = 200
        distribute([n1, n2, n3], axis="x")
        self.assertEqual(n2.x, 200)

        # Equal spacing along y: gap = (340 - 40 - 40) / 2 = 130 -> n2.y = 170
        distribute([n1, n2, n3], axis="y")
        self.assertEqual(n2.y, 170)

        # Fixed gap along x and y
        distribute([n1, n2, n3], axis="x", gap=20)
        self.assertEqual((n2.x, n3.x), (120, 240))
        distribute([n1, n2, n3], axis="y", gap=10)
        self.assertEqual((n2.y, n3.y), (50, 100))

        with self.assertRaises(ValueError):
            distribute([n1, n2], axis="z")  # type: ignore[arg-type]

    def test_stack_directions_and_cross_align(self) -> None:
        d = Diagram()
        a = d.add_node("A", x=100, y=100, width=100, height=60)
        b = d.add_node("B", x=300, y=300, width=140, height=80)

        stack([a], direction="down")  # < 2 nodes no-op
        self.assertEqual((a.x, a.y), (100, 100))

        stack([a, b], direction="down", gap=40, align_cross="center")
        self.assertEqual((b.x, b.y), (80, 200))

        stack([a, b], direction="up", gap=20, align_cross="end")
        self.assertEqual((b.x, b.y), (60, 0))

        stack([a, b], direction="right", gap=30, align_cross="start")
        self.assertEqual((b.x, b.y), (230, 100))

        stack([a, b], direction="left", gap=20, align_cross=None)
        self.assertEqual(b.x, -60)

        with self.assertRaises(ValueError):
            stack([a, b], direction="diag")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            stack([a, b], align_cross="bad")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
