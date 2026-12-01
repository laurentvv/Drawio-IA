"""Tests for graph integrity and structural validation."""

from __future__ import annotations

import unittest

from drawio_ia import Diagram, validate_diagram


class IntegrityTest(unittest.TestCase):
    def test_clean_connected_diagram_has_no_issues(self) -> None:
        d = Diagram()
        a = d.add_node("A")
        b = d.add_node("B", x=240)
        d.add_edge(a, b)
        self.assertEqual(d.validate(), [])

    def test_duplicate_empty_and_reserved_ids(self) -> None:
        d = Diagram()
        a = d.add_node("A")
        b = d.add_node("B")
        e = d.add_edge(a, b)
        a.id = ""
        b.id = "1"
        e.id = "1"
        issues = d.validate(check_orphans=False)
        codes = [i.code for i in issues]
        self.assertEqual(codes.count("duplicate_id"), 3)

    def test_missing_parent_and_parent_cycle(self) -> None:
        d = Diagram()
        g1 = d.add_group("G1")
        g2 = d.add_group("G2", parent=g1)
        n1 = d.add_node("N1", parent=g2)
        n2 = d.add_node("N2")
        d.add_edge(n1, n2)

        # Break node parent and create cycle g1 -> g2 -> g1
        n2.parent = "missing_g"
        g1.parent = g2.id
        issues = d.validate()
        parent_issues = [i for i in issues if i.code == "missing_parent"]
        self.assertEqual({i.cell_id for i in parent_issues}, {"g1", "g2", "n2"})

        # Group with unknown parent
        d2 = Diagram()
        bad_g = d2.add_group("Bad")
        bad_g.parent = "unknown"
        self.assertEqual(
            [i.code for i in validate_diagram(d2)],
            ["missing_parent"],
        )

    def test_missing_endpoints_self_loops_and_orphans(self) -> None:
        d = Diagram()
        a = d.add_node("A")
        b = d.add_node("B")
        d.add_node("Orphan")
        e1 = d.add_edge(a, a)
        e2 = d.add_edge(a, b)
        e2.source = "ghost_src"
        e2.target = "ghost_tgt"

        issues = d.validate()
        codes = [i.code for i in issues]
        self.assertEqual(codes.count("missing_endpoint"), 2)
        self.assertEqual(codes.count("self_loop"), 1)
        self.assertEqual(codes.count("orphan_node"), 2)  # b and Orphan

        suppressed = d.validate(check_orphans=False, check_self_loops=False)
        self.assertEqual([i.code for i in suppressed], ["missing_endpoint", "missing_endpoint"])
        self.assertEqual(e1.id, "e1")

    def test_optional_cycle_detection_dag_vs_cycle(self) -> None:
        dag = Diagram()
        n1 = dag.add_node("1")
        n2 = dag.add_node("2")
        n3 = dag.add_node("3")
        dag.add_edge(n1, n2)
        dag.add_edge(n2, n3)
        dag.add_edge(n1, n3)
        self.assertEqual(dag.validate(check_cycles=True), [])

        cyclic = Diagram()
        a = cyclic.add_node("A")
        b = cyclic.add_node("B")
        c = cyclic.add_node("C")
        cyclic.add_edge(a, b)
        cyclic.add_edge(b, c)
        cyclic.add_edge(c, a)

        self.assertEqual(cyclic.validate(check_cycles=False), [])
        cycle_issues = cyclic.validate(check_cycles=True)
        self.assertEqual(len(cycle_issues), 1)
        self.assertEqual(cycle_issues[0].code, "cycle")
        self.assertIn("n1 -> n2 -> n3 -> n1", cycle_issues[0].message)


if __name__ == "__main__":
    unittest.main()
