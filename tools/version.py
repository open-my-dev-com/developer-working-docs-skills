#!/usr/bin/env python3
"""The version of the plugin, which the three plugin manifests carry.

    python3 tools/version.py            show it, and fail when the manifests differ
    python3 tools/version.py 0.3.0      set it in every manifest
    python3 tools/version.py --notes [0.2.0]
                                        what CHANGELOG.md says about the current (or the named) version

Claude Code keeps a user on the installed copy until this string changes, so a release that
users should receive needs a new version.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = [".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".antigravity-plugin/plugin.json"]


def notes(version: str) -> str:
    """The section of CHANGELOG.md under '## <version>', without its heading."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    section = re.search(rf"(?ms)^## {re.escape(version)}[ \t]*\n(.*?)(?=^## |\Z)", text)
    return section.group(1).strip() if section else ""


def main() -> int:
    found = {name: json.loads((ROOT / name).read_text(encoding="utf-8")).get("version") for name in MANIFESTS}
    if len(sys.argv) == 1 or sys.argv[1] == "--notes":
        if len(set(found.values())) != 1:
            for name, version in found.items():
                print(f"{version}  {name}")
            print("the manifests do not carry the same version")
            return 1
        version = sys.argv[2] if len(sys.argv) > 2 else next(iter(found.values()))
        said = notes(version)
        if not said:
            print(f"CHANGELOG.md has no section '## {version}', or it is empty: write what this version changes")
            return 1
        upgrade = (ROOT / "skills" / "upgrade-dev-docs" / "references" / "upgrade-notes.md").read_text(encoding="utf-8")
        if not re.search(rf"(?m)^## {re.escape(version)}[ \t]*$", upgrade):
            print(f"skills/upgrade-dev-docs/references/upgrade-notes.md has no section '## {version}': say what this version asks "
                  "of a project that already has documents, or 'Nothing to do'")
            return 1
        if len(sys.argv) == 1:
            for name in found:
                print(f"{version}  {name}")
        else:
            print(said)
        return 0
    new = sys.argv[1]
    if not re.fullmatch(r"\d+\.\d+\.\d+", new):
        print("a version is three numbers, such as 0.3.0")
        return 1
    for name in MANIFESTS:
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        changed, count = re.subn(r'("version"\s*:\s*")[^"]*(")', rf"\g<1>{new}\g<2>", text, count=1)
        if count != 1:
            print(f"{name}: no version field")
            return 1
        path.write_text(changed, encoding="utf-8")
        print(f"{found[name]} -> {new}  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
