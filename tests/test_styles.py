"""Unit tests for composable draw.io styles and named palette presets."""

from __future__ import annotations

import unittest

from drawio_ia.styles import (
    BLUE,
    DASHED_EDGE,
    DB_CYLINDER,
    EDGE,
    ELLIPSE,
    GREEN,
    GREY,
    ORANGE,
    PURPLE,
    RED,
    VERTEX,
    YELLOW,
    Style,
    format_style,
    parse_style,
)


class StylesTest(unittest.TestCase):
    def test_parse_style_handles_tokens_dedup_and_equals(self) -> None:
        self.assertEqual(parse_style(""), {})
        self.assertEqual(parse_style(" ; ; "), {})
        parsed = parse_style(
            " ellipse ; rounded = 1 ; custom=a=b ; rounded=0 ; html=1; "
        )
        self.assertEqual(
            parsed,
            {
                "ellipse": None,
                "rounded": "0",
                "custom": "a=b",
                "html": "1",
            },
        )

    def test_parse_style_invalid_empty_key_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_style("=1;html=1;")

    def test_format_style_types_and_validation(self) -> None:
        self.assertEqual(format_style({}), "")
        formatted = format_style(
            {
                "ellipse": None,
                "rounded": True,
                "shadow": False,
                "exitX": 0.5,
                "gridSize": 10,
                "fillColor": "#dae8fc",
            }
        )
        self.assertEqual(
            formatted,
            "ellipse;rounded=1;shadow=0;exitX=0.5;gridSize=10;fillColor=#dae8fc;",
        )
        for bad_key in ("", "a;b", "a=b"):
            with self.assertRaises(ValueError):
                format_style({bad_key: "1"})
        with self.assertRaises(ValueError):
            format_style({"fillColor": "#fff;bad"})

    def test_style_composition_and_immutability(self) -> None:
        base = Style.parse("rounded=1;whiteSpace=wrap;html=1;")
        derived = base.with_("dashed", fillColor="#dae8fc", rounded=0)
        self.assertEqual(base.to_string(), "rounded=1;whiteSpace=wrap;html=1;")
        self.assertEqual(
            derived.to_string(),
            "rounded=0;whiteSpace=wrap;html=1;dashed;fillColor=#dae8fc;",
        )
        stripped = derived.without("dashed", "missing")
        self.assertNotIn("dashed", stripped)
        self.assertEqual(stripped.get("fillColor"), "#dae8fc")
        self.assertIsNone(stripped.get("missing"))

        merged = base | {"strokeColor": "#6c8ebf"}
        self.assertEqual(merged["strokeColor"], "#6c8ebf")
        merged_str = base.merge("html=0;glass=1;")
        self.assertEqual(merged_str["html"], "0")
        self.assertEqual(merged_str["glass"], "1")

    def test_style_mapping_dunder_methods(self) -> None:
        s1 = Style({"rounded": 1, "html": True})
        s2 = Style("rounded=1;html=1;")
        self.assertEqual(s1, s2)
        self.assertNotEqual(s1, "rounded=1;html=1;")
        self.assertEqual(hash(s1), hash(s2))
        self.assertEqual(len(s1), 2)
        self.assertIn("rounded", s1)
        self.assertEqual(s1.as_dict(), {"rounded": "1", "html": "1"})
        self.assertEqual(str(s1), "rounded=1;html=1;")
        self.assertEqual(repr(s1), "Style('rounded=1;html=1;')")

    def test_named_presets(self) -> None:
        self.assertEqual(VERTEX.to_string(), "rounded=1;whiteSpace=wrap;html=1;")
        self.assertEqual(
            EDGE.to_string(),
            "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;",
        )
        self.assertEqual(DASHED_EDGE["dashed"], "1")
        self.assertEqual(DB_CYLINDER["shape"], "cylinder3")
        self.assertIn("ellipse", ELLIPSE)
        self.assertIsNone(ELLIPSE["ellipse"])
        for preset in (BLUE, ORANGE, RED, YELLOW, GREEN, PURPLE, GREY):
            self.assertEqual(preset["rounded"], "1")
            self.assertIn("fillColor", preset)
            self.assertIn("strokeColor", preset)


if __name__ == "__main__":
    unittest.main()
