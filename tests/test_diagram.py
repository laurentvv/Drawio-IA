"""Smoke tests for the draw.io XML writer (stdlib unittest, no dependencies)."""

import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from drawio_ia import Diagram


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


if __name__ == "__main__":
    unittest.main()
