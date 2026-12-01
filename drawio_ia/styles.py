"""Composable draw.io style strings and named palette presets.

draw.io stores cell styles as semicolon-separated ``key=value`` pairs plus
optional bare shape flags (such as ``ellipse``). This module parses,
deduplicates, normalizes, and composes those strings using only the stdlib.
"""

from __future__ import annotations

from collections.abc import Mapping

StyleValue = str | int | float | bool | None


def _normalize_entry(key: str, value: StyleValue) -> tuple[str, str | None]:
    """Validate and convert a style key/value pair to canonical strings."""
    clean_key = key.strip()
    if not clean_key or ";" in clean_key or "=" in clean_key:
        raise ValueError(f"invalid style key: {key!r}")
    if value is None:
        return clean_key, None
    # Check bool before int because bool is a subclass of int.
    if isinstance(value, bool):
        val_str = "1" if value else "0"
    else:
        val_str = str(value).strip()
    if ";" in val_str:
        raise ValueError(f"invalid style value for {clean_key!r}: {value!r}")
    return clean_key, val_str


def parse_style(raw: str) -> dict[str, str | None]:
    """Parse a draw.io style string into an ordered dict (last key wins)."""
    entries: dict[str, str | None] = {}
    for part in raw.split(";"):
        token = part.strip()
        if not token:
            continue
        if "=" in token:
            key, val = token.split("=", 1)
            clean_key = key.strip()
            if not clean_key:
                raise ValueError(f"invalid style entry: {token!r}")
            entries[clean_key] = val.strip()
        else:
            entries[token] = None
    return entries


def format_style(entries: Mapping[str, StyleValue]) -> str:
    """Format a mapping of style entries back into a draw.io style string."""
    if not entries:
        return ""
    parts: list[str] = []
    for key, value in entries.items():
        clean_key, val_str = _normalize_entry(key, value)
        parts.append(clean_key if val_str is None else f"{clean_key}={val_str}")
    return ";".join(parts) + ";"


class Style:
    """Immutable, composable representation of a draw.io cell style."""

    __slots__ = ("_entries",)
    _entries: dict[str, str | None]

    def __init__(
        self,
        base: str | Style | Mapping[str, StyleValue] = "",
        **overrides: StyleValue,
    ) -> None:
        entries: dict[str, str | None] = {}
        if isinstance(base, Style):
            entries.update(base._entries)
        elif isinstance(base, str):
            entries.update(parse_style(base))
        else:
            for key, value in base.items():
                clean_key, val_str = _normalize_entry(key, value)
                entries[clean_key] = val_str
        for key, value in overrides.items():
            clean_key, val_str = _normalize_entry(key, value)
            entries[clean_key] = val_str
        self._entries = entries

    @classmethod
    def _from_entries(cls, entries: dict[str, str | None]) -> Style:
        result = cls.__new__(cls)
        result._entries = entries
        return result

    @classmethod
    def parse(cls, raw: str) -> Style:
        """Create a ``Style`` from a raw draw.io style string."""
        return cls(raw)

    def to_string(self) -> str:
        """Serialize the style to a semicolon-terminated draw.io string."""
        return format_style(self._entries)

    def as_dict(self) -> dict[str, str | None]:
        """Return a shallow copy of the underlying ordered entries."""
        return dict(self._entries)

    def with_(self, *flags: str, **overrides: StyleValue) -> Style:
        """Return a new ``Style`` with bare flags and key/value overrides."""
        entries = dict(self._entries)
        for flag in flags:
            clean_flag, _ = _normalize_entry(flag, None)
            entries[clean_flag] = None
        for key, value in overrides.items():
            clean_key, val_str = _normalize_entry(key, value)
            entries[clean_key] = val_str
        return self._from_entries(entries)

    def without(self, *keys: str) -> Style:
        """Return a new ``Style`` with the given keys removed."""
        omit = set(keys)
        return self._from_entries(
            {k: v for k, v in self._entries.items() if k not in omit}
        )

    def merge(self, other: str | Style | Mapping[str, StyleValue]) -> Style:
        """Return a new ``Style`` with entries from ``other`` applied on top."""
        other_style = other if isinstance(other, Style) else Style(other)
        entries = dict(self._entries)
        entries.update(other_style._entries)
        return self._from_entries(entries)

    def __or__(self, other: str | Style | Mapping[str, StyleValue]) -> Style:
        return self.merge(other)

    def get(self, key: str, default: str | None = None) -> str | None:
        return self._entries.get(key, default)

    def __getitem__(self, key: str) -> str | None:
        return self._entries[key]

    def __contains__(self, key: object) -> bool:
        return key in self._entries

    def __len__(self) -> int:
        return len(self._entries)

    def __str__(self) -> str:
        return self.to_string()

    def __repr__(self) -> str:
        return f"Style({self.to_string()!r})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Style):
            return self._entries == other._entries
        return NotImplemented

    def __hash__(self) -> int:
        return hash(frozenset(self._entries.items()))


VERTEX = Style("rounded=1;whiteSpace=wrap;html=1;")
EDGE = Style("edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;")
DASHED_EDGE = EDGE.with_(dashed=1, strokeColor="#666666")

BLUE = VERTEX.with_(fillColor="#dae8fc", strokeColor="#6c8ebf")
ORANGE = VERTEX.with_(fillColor="#ffe6cc", strokeColor="#d79b00")
RED = VERTEX.with_(fillColor="#f8cecc", strokeColor="#b85450")
YELLOW = VERTEX.with_(fillColor="#fff2cc", strokeColor="#d6b656")
GREEN = VERTEX.with_(fillColor="#d5e8d4", strokeColor="#82b366")
PURPLE = VERTEX.with_(fillColor="#e1d5e7", strokeColor="#9673a6")
GREY = VERTEX.with_(fillColor="#f5f5f5", strokeColor="#666666")

DB_CYLINDER = Style(
    "shape=cylinder3;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;"
)
ELLIPSE = Style(
    "ellipse;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;"
)
GROUP = Style("group;container=1;")
CONTAINER = Style(
    "swimlane;whiteSpace=wrap;html=1;startSize=30;fillColor=#f5f5f5;strokeColor=#666666;"
)

__all__ = [
    "BLUE",
    "CONTAINER",
    "DASHED_EDGE",
    "DB_CYLINDER",
    "EDGE",
    "ELLIPSE",
    "GREEN",
    "GREY",
    "GROUP",
    "ORANGE",
    "PURPLE",
    "RED",
    "VERTEX",
    "YELLOW",
    "Style",
    "StyleValue",
    "format_style",
    "parse_style",
]
