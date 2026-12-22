#!/usr/bin/env python3
"""After a source file of a working document was written, run that document's own check and hand the errors back.

Called by the PostToolUse hook for Edit and Write. It reads the hook's JSON from standard input, looks at the
file that was written, and does nothing unless it is a JSON file under `<document>/source/` of a document these
skills keep. Then it runs the renderer of that document with `--check` (nothing is written) and, when the
check reports errors, returns them as context for the assistant. A valid source produces no output at all.

The check is the same one the skill runs before rendering; the hook only makes sure it is not forgotten after an edit.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

# the folder that holds `source/`, by the end of its path -> the skill whose renderer checks it
DOCUMENTS = {
    ("docs", "requirements"): "write-requirements-spec-html",
    ("docs", "decisions"): "track-decisions",
    ("docs", "rules"): "define-working-rules",
    ("docs", "rules", "coding"): "define-coding-rules",
    ("docs", "processes"): "write-business-process-html",
    ("docs", "plan"): "write-project-plan-html",
    ("docs", "design", "architecture"): "write-system-architecture-html",
    ("docs", "design", "database"): "write-database-design-html",
    ("docs", "design", "codes"): "write-code-definitions-html",
    ("docs", "design", "ui"): "define-ui-design",
    ("docs", "design", "screens"): "write-screen-design-html",
    ("docs", "design", "api"): "write-api-design-html",
    ("docs", "design", "environment"): "write-environment-design-html",
    ("docs", "design", "operation"): "write-operation-scenario-html",
}
SHOWN = 12


def document_of(path: Path):
    """(root of the document, skill) for a file under <root>/source/, or None."""
    parts = path.parts
    for index in range(len(parts) - 1, 0, -1):
        if parts[index] == "source":
            root = Path(*parts[:index])
            for tail, skill in DOCUMENTS.items():
                if tuple(root.parts[-len(tail):]) == tail:
                    return root, skill
            return None
    return None


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    name = (event.get("tool_input") or {}).get("file_path") if isinstance(event, dict) else None
    if not name or not str(name).endswith(".json"):
        return 0
    path = Path(str(name))
    if not path.is_absolute():
        path = Path(str(event.get("cwd") or ".")) / path
    found = document_of(path)
    if not found:
        return 0
    root, skill = found
    script = Path(__file__).resolve().parent.parent / "skills" / skill / "scripts" / "render_spec.py"
    if not script.is_file() or not (root / "source").is_dir():
        return 0
    try:
        done = subprocess.run([sys.executable, str(script), str(root), "--check"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=45)
    except (OSError, subprocess.TimeoutExpired):
        return 0
    lines = [line.strip() for line in (done.stderr + "\n" + done.stdout).splitlines() if line.strip()]
    errors = [line for line in lines if line.startswith("ERROR")]
    if done.returncode == 0 and not errors:
        return 0
    if not errors:      # the check stopped without naming an error line: pass on its last words
        errors = lines[-3:]
    where = "/".join(root.parts[-3:] if root.parts[-2] == "design" else root.parts[-2:])
    text = (f"{where} does not pass its check after this edit ({len(errors)} to correct). "
            "If more files of this change are still to be written, write them first; otherwise correct these before rendering:\n"
            + "\n".join(f"- {line}" for line in errors[:SHOWN])
            + (f"\n- ... and {len(errors) - SHOWN} more: run the renderer with --check to see all" if len(errors) > SHOWN else ""))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
