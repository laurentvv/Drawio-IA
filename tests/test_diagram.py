"""Unit and integration tests for the draw.io XML writer (stdlib unittest)."""

from __future__ import annotations

import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from drawio_ia import Diagram, Edge, Node, Style
from drawio_ia.styles import BLUE, DASHED_EDGE, EDGE, VERTEX


class DiagramTest(unittest.TestCase):
    def test_to_xml_structure(self) -> None:
        diagram = Diagram(name="Flow")
        a = diagram.add_node("A")
        b = diagram.add_node("B")
        diagram.add_edge(a, b, "next")
        root = diagram.to_xml()
        self.assertEqual(root.tag, "mxfile")
        (diagram_el,) = root.findall("diagram")
        self.assertEqual(diagram_el.get("name"), "Flow")
        cells = diagram_el.findall(".//mxCell")
        vertices = [c for c in cells if c.get("vertex") == "1"]
        edges = [c for c in cells if c.get("edge") == "1"]
        self.assertEqual(len(vertices), 2)
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0].get("source"), a.id)
        self.assertEqual(edges[0].get("target"), b.id)

    def test_save_writes_parseable_xml(self) -> None:
        diagram = Diagram()
        diagram.add_node("only")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.drawio"
            saved = diagram.save(path)
            self.assertEqual(saved, path)
            root = ET.parse(path).getroot()
        self.assertEqual(root.tag, "mxfile")

    def test_labels_are_escaped(self) -> None:
        diagram = Diagram()
        diagram.add_node("a < b & c")
        root = diagram.to_xml()
        (cell,) = [c for c in root.findall(".//mxCell") if c.get("vertex") == "1"]
        self.assertEqual(cell.get("value"), "a < b & c")

    def test_unknown_edge_reference_raises(self) -> None:
        diagram = Diagram()
        with self.assertRaises(KeyError):
            diagram.add_edge("ghost", "n1")

    def test_add_edge_by_string_id_and_mixed(self) -> None:
        diagram = Diagram()
        a = diagram.add_node("A")
        b = diagram.add_node("B")
        e1 = diagram.add_edge("n1", "n2", "str-str")
        e2 = diagram.add_edge(a, "n2", "node-str")
        e3 = diagram.add_edge("n1", b, "str-node")
        self.assertEqual((e1.source, e1.target), ("n1", "n2"))
        self.assertEqual((e2.source, e2.target), ("n1", "n2"))
        self.assertEqual((e3.source, e3.target), ("n1", "n2"))

    def test_foreign_or_detached_node_raises(self) -> None:
        d1 = Diagram()
        d2 = Diagram()
        n1_d1 = d1.add_node("First")
        n1_d2 = d2.add_node("Other")
        detached = Node("Detached", id="n1")
        with self.assertRaises(KeyError):
            d1.add_edge(n1_d1, n1_d2)
        with self.assertRaises(KeyError):
            d1.add_edge(detached, n1_d1)

    def test_default_and_custom_styles_and_deduplication(self) -> None:
        diagram = Diagram()
        n_default = diagram.add_node("Default")
        n_styled = diagram.add_node(
            "Styled",
            style="rounded=1;whiteSpace=wrap;rounded=0;fillColor=#dae8fc;",
        )
        n_preset = diagram.add_node("Preset", style=BLUE)
        e_default = diagram.add_edge(n_default, n_styled)
        e_custom = diagram.add_edge(
            n_styled,
            n_preset,
            style=DASHED_EDGE.with_(exitX=1, exitY=0.5),
        )
        self.assertEqual(n_default.style, VERTEX.to_string())
        self.assertEqual(
            n_styled.style,
            "rounded=0;whiteSpace=wrap;fillColor=#dae8fc;",
        )
        self.assertEqual(n_preset.style, BLUE.to_string())
        self.assertEqual(e_default.style, EDGE.to_string())
        self.assertIn("dashed=1;", e_custom.style)
        self.assertIn("exitX=1;", e_custom.style)

        # Direct Node / Edge construction with Style at runtime also normalizes.
        direct_node = Node("Direct", style=Style("rounded=1;rounded=0;"))  # type: ignore[arg-type]
        direct_edge = Edge("n1", "n2", style=EDGE)  # type: ignore[arg-type]
        self.assertEqual(direct_node.style, "rounded=0;")
        self.assertEqual(direct_edge.style, EDGE.to_string())

    def test_save_creates_nested_dirs_utf8_lf(self) -> None:
        diagram = Diagram()
        diagram.add_node("Nested")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "dir" / "diagram.drawio"
            diagram.save(path)
            raw = path.read_bytes()
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))
        self.assertEqual(raw.decode("utf-8"), diagram.to_string() + "\n")

    def test_to_string_is_idempotent_and_deterministic(self) -> None:
        def build_sample() -> Diagram:
            d = Diagram(name="Det")
            a = d.add_node("Alpha", x=10, y=20)
            b = d.add_node("Beta", x=200, y=20)
            d.add_edge(a, b, "link")
            return d

        d1 = build_sample()
        self.assertEqual(d1.to_string(), d1.to_string())
        self.assertEqual(d1.to_string(), build_sample().to_string())

    def test_unicode_and_emoji_roundtrip(self) -> None:
        label = "Serveur 🚀 — café & <tag>"
        diagram = Diagram(name="Été ☀️")
        n = diagram.add_node(label)
        diagram.add_edge(n, n, "boucle 🔄")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "unicode.drawio"
            diagram.save(path)
            root = ET.parse(path).getroot()
        (diag_el,) = root.findall("diagram")
        self.assertEqual(diag_el.get("name"), "Été ☀️")
        cells = {c.get("id"): c for c in diag_el.findall(".//mxCell")}
        self.assertEqual(cells["n1"].get("value"), label)
        self.assertEqual(cells["e1"].get("value"), "boucle 🔄")


if __name__ == "__main__":
    unittest.main()
