#!/usr/bin/env python3
"""Rebuild icons.json and icon-tags.json from a lucide-static package.

    npm pack lucide-static@<version> && tar xzf lucide-static-<version>.tgz
    python3 build_icons.py package/

Only run this to move to another Lucide version. Nothing is fetched here: the package is
downloaded and unpacked by hand, so the version is a deliberate choice. Every icon is
checked to hold nothing but plain shapes; one that holds anything else stops the build.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
SHAPES = {"path", "circle", "rect", "line", "ellipse", "polyline", "polygon"}
ATTRIBUTES = {"d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "x2", "y1", "y2", "width", "height", "points"}
VALUE = re.compile(r"[-0-9a-zA-Z., ]*")


def body(path: Path) -> str:
    root = ElementTree.parse(path).getroot()
    parts = []
    for element in root:
        tag = element.tag.rsplit("}", 1)[-1]
        if tag not in SHAPES or len(element) or (element.text or "").strip():
            raise SystemExit(f"{path.name}: unexpected element <{tag}>")
        attributes = []
        for key, value in element.attrib.items():
            if (key, value) == ("fill", "currentColor"):  # the few icons with a filled dot
                attributes.append('fill="currentColor"')
                continue
            if key not in ATTRIBUTES or not VALUE.fullmatch(value):
                raise SystemExit(f"{path.name}: unexpected attribute {key}=\"{value}\"")
            attributes.append(f'{key}="{value}"')
        parts.append(f"<{tag} {' '.join(attributes)}/>")
    if not parts:
        raise SystemExit(f"{path.name}: empty icon")
    return "".join(parts)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    package = Path(sys.argv[1])
    version = json.loads((package / "package.json").read_text(encoding="utf-8"))["version"]
    icons = {path.stem: body(path) for path in sorted((package / "icons").glob("*.svg"))}
    tags = json.loads((package / "tags.json").read_text(encoding="utf-8"))
    tags = {name: " ".join(dict.fromkeys(words)) for name, words in sorted(tags.items()) if name in icons}
    dump = {"ensure_ascii": False, "separators": (",", ":")}
    (HERE / "icons.json").write_text(
        json.dumps({"source": "lucide-static", "version": version, "icons": icons}, **dump) + "\n", encoding="utf-8")
    (HERE / "icon-tags.json").write_text(json.dumps(tags, **dump) + "\n", encoding="utf-8")
    (HERE / "icons-LICENSE.txt").write_text((package / "LICENSE").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"lucide-static {version}: {len(icons)} icons, {len(tags)} with tags")


if __name__ == "__main__":
    main()
