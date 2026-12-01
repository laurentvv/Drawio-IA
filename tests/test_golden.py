"""Golden-file regression test against examples/deployment.drawio."""

from __future__ import annotations

import importlib.util
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from types import ModuleType

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_example_module() -> ModuleType:
    script_path = _REPO_ROOT / "examples" / "deployment_example.py"
    spec = importlib.util.spec_from_file_location("deployment_example", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GoldenDeploymentTest(unittest.TestCase):
    def test_deployment_example_matches_golden_file(self) -> None:
        module = _load_example_module()
        golden_path = _REPO_ROOT / "examples" / "deployment.drawio"
        generated = module.build().to_string() + "\n"
        expected = golden_path.read_text(encoding="utf-8")
        self.assertEqual(generated, expected)

        root = ET.fromstring(generated)
        cells = root.findall(".//mxCell")
        vertices = [c for c in cells if c.get("vertex") == "1"]
        edges = [c for c in cells if c.get("edge") == "1"]
        self.assertEqual(len(vertices), 9)
        self.assertEqual(len(edges), 9)


if __name__ == "__main__":
    unittest.main()
