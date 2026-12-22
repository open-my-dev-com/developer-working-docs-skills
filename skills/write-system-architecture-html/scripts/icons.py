"""Icons for architecture diagrams.

All icons of Lucide (https://lucide.dev), ISC License; see icons-LICENSE.txt. The data is in
icons.json, built from a pinned lucide-static package by build_icons.py; nothing is fetched
when a document is rendered. Each value is the content of a 24x24 SVG drawn with a 2px round
stroke and no fill.

The set is large, so it is read only when an icon is first asked for, and a rendered
document holds only the icons it uses.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


class _Icons:
    """Behaves like a read-only dict of icon name to SVG content, loaded on first use."""

    def __init__(self) -> None:
        self._data: dict | None = None

    def _load(self) -> dict:
        if self._data is None:
            self._data = json.loads((HERE / "icons.json").read_text(encoding="utf-8"))
        return self._data

    @property
    def version(self) -> str:
        return self._load()["version"]

    def __contains__(self, name: object) -> bool:
        return name in self._load()["icons"]

    def get(self, name: str, default: str | None = None) -> str | None:
        return self._load()["icons"].get(name, default)

    def __len__(self) -> int:
        return len(self._load()["icons"])

    def names(self) -> list[str]:
        return list(self._load()["icons"])


ICONS = _Icons()


def search(words: list[str], limit: int = 30) -> list[tuple[str, str]]:
    """Icons whose name or tags hold every word, best matches first: (name, tags)."""
    tags = json.loads((HERE / "icon-tags.json").read_text(encoding="utf-8"))
    words = [word.lower() for word in words if word.strip()]
    found = []
    for name in ICONS.names():
        text = tags.get(name, "")
        parts, tagged = name.split("-"), text.split()
        if not all(word in name or word in text for word in words):
            continue
        score = sum(6 if word == name else 4 if word in parts else 3 if word in tagged
                    else 2 if word in name else 1 for word in words)
        found.append((-score, len(name), name, text))
    return [(name, text) for _, _, name, text in sorted(found)[:limit]]
