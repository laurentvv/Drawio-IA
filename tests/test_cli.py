"""Tests for the drawio-ia CLI entry point."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from drawio_ia import __version__
from drawio_ia.cli import build_example, main


class CliTest(unittest.TestCase):
    def test_build_example_structure(self) -> None:
        diagram = build_example()
        self.assertEqual(diagram.name, "Example")
        self.assertEqual(len(diagram.nodes), 3)
        self.assertEqual(len(diagram.edges), 2)

    def test_main_example_writes_file(self) -> None:
        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "nested" / "sample.drawio"
            with contextlib.redirect_stdout(buf):
                rc = main(["example", str(out_path)])
            self.assertEqual(rc, 0)
            self.assertIn(f"wrote {out_path}", buf.getvalue())
            root = ET.parse(out_path).getroot()
        self.assertEqual(root.tag, "mxfile")

    def test_main_version_prints_and_exits_zero(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
            main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertEqual(buf.getvalue().strip(), f"drawio-ia {__version__}")


if __name__ == "__main__":
    unittest.main()
