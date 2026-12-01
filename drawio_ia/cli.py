"""Command-line entry point."""

from __future__ import annotations

import argparse

from . import __version__
from .diagram import Diagram


def build_example() -> Diagram:
    """A small sample flow diagram used by the ``example`` subcommand."""
    diagram = Diagram(name="Example")
    start = diagram.add_node("Start", x=200, y=40)
    work = diagram.add_node("Do the work", x=200, y=160)
    end = diagram.add_node("Done", x=200, y=280)
    diagram.add_edge(start, work)
    diagram.add_edge(work, end, "ok")
    return diagram


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="drawio-ia",
        description="Generate draw.io (.drawio) diagrams from Python.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    example = sub.add_parser("example", help="write a sample flow diagram")
    example.add_argument("output", nargs="?", default="example.drawio")
    args = parser.parse_args(argv)
    if args.command == "example":
        path = build_example().save(args.output)
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
