# Drawio-IA

Python toolkit to generate [draw.io](https://www.drawio.com/) (`.drawio`) diagram
files from code — no GUI, no runtime dependency (the writer uses only the
standard library).

## Install

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/):

```bash
uv sync
```

## Usage

```python
from drawio_ia import Diagram

diagram = Diagram(name="Flow")
start = diagram.add_node("Start", x=200, y=40)
work = diagram.add_node("Do the work", x=200, y=160)
diagram.add_edge(start, work, "go")
diagram.save("flow.drawio")
```

Open the generated file in draw.io (desktop app or app.diagrams.net).

CLI:

```bash
uv run drawio-ia example out.drawio
```

## Development

```bash
uv run -m unittest discover -s tests   # tests
uvx ruff@0.16.9 check .                # lint (pinned version)
uv run drawio-ia example scratch/example.drawio  # CLI smoke
```

## Scope

Generation of draw.io XML (mxGraph model) only. Rendering/export to PNG, PDF or
SVG relies on the draw.io desktop app or export tooling and is out of scope for
now.
