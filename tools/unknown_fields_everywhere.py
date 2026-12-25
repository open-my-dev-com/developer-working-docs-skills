#!/usr/bin/env python3
"""Every render names a field it does not read, and never names one that is read.

A source file with a misspelt field, or with the name another skill uses, rendered without a word, and what was
written in that field was missing from the page. Each render_spec.py now warns about a field that no script reads.
A wrong warning is worse than none: told that a valid field "is not read and is not shown", an agent deletes what the
user wrote. So this guards both sides, for every skill that has a render_spec.py:

- the lines that do the work are the same in every render (the scripts share no module);
- safe: the example as committed renders without such a warning, and so does every document of the same kind that
  the example of another skill holds; a field that a script of another skill keeps in a document (what a document had
  seen of the requirements, the id of a drawing) is not named either;
- works: a field name with one letter doubled, put into a source file of the example (the file itself and objects
  inside it), is named when the example is rendered;
- documented: every object written as JSON in SKILL.md and the references passes the same check, and every lowercase
  name they give in backticks is one a script can read, or is listed below as not being a field.

    python3 tools/unknown_fields_everywhere.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
START = "# --- fields that no script of this skill reads"
END = "# --- end of the fields that no script of this skill reads ---"
SAID = ("is not read by this render", "is not a field of")
NAME = re.compile(r"[a-z][a-z0-9_]*\Z")

# Where the document of an example is, under assets/example, when it is not the example folder itself.
DOCUMENT = {"define-coding-rules": "docs/rules/coding", "define-working-rules": "docs/rules",
            "write-api-design-html": "design/api", "write-code-definitions-html": "codes",
            "write-environment-design-html": "design/environment", "write-module-design-html": "design/modules",
            "write-operation-scenario-html": "design/operation", "write-screen-design-html": "screens"}

# The folder a document is kept in, in the example of another skill, and the skill whose render reads it.
KIND = {"requirements": "write-requirements-spec-html", "decisions": "track-decisions", "plan": "write-project-plan-html",
        "architecture": "write-system-architecture-html", "database": "write-database-design-html",
        "codes": "write-code-definitions-html", "api": "write-api-design-html", "screens": "write-screen-design-html",
        "ui": "define-ui-design", "environment": "write-environment-design-html", "modules": "write-module-design-html",
        "operation": "write-operation-scenario-html", "rules": "define-working-rules", "coding": "define-coding-rules"}

# Fields of a committed example that no script reads: each is a true finding that waits for a decision (draw it, or
# take it out of the example), not a wrong warning. Remove the entry when it is settled; an entry that no longer
# warns is an error here.
KNOWN_UNREAD = {"write-environment-design-html": {"version_basis"}}

# Lowercase words that SKILL.md or a reference gives in backticks and that are not fields of the source of that skill.
NOT_FIELDS = {
    "": {"python", "python3", "true", "false", "null",       # commands and JSON words
         "de", "fr", "ja", "ko", "pt", "vi"},                 # language codes
    "define-ui-design": {"invoice"},                          # the key of a frame, as an example
    "write-api-design-html": {"fk_orders_member", "function", "grpc", "socket"},       # a constraint name; kinds of interface in prose
    "write-business-process-html": {"banknote", "bell", "bot", "calculator", "clock", "cog", "headset", "pencil", "printer",
                                    "send", "smartphone", "store", "truck", "warehouse"},       # icon names
    "write-code-definitions-html": {"asc", "desc", "enum"},   # sort orders; the word of the API design
    "write-database-design-html": {"datetime", "decimal", "integer"},       # types, shown as written
    "write-environment-design-html": {"create_before_destroy", "ignore_changes", "prevent_destroy",       # held by 'lifecycle', printed as written
                                      "arn", "engine", "engine_version", "tags"},       # an attribute and arguments of a resource type
    "write-module-design-html": {"dirty", "integer", "order_id"},       # values and a name in an example
    "write-operation-scenario-html": {"healthy"},             # a word of a command's output
    "write-requirements-spec-html": {"chat", "email", "interview", "issue", "verbal", "web", "implementation",       # kinds of source
                                     "common", "phase1", "phase2",       # keys the author chooses
                                     "reflected_in", "withdrawn_at"},       # a field of the decision register; a column in an example
    "write-screen-design-html": {"address", "address_detail", "postcode", "edit",       # item and action keys in an example
                                 "datetime", "digits"},       # types, shown through the labels
    "write-unit-test-spec-html": {"catch", "if", "switch", "fails", "keeps", "only_if", "takes"},       # words of code; fields of the module design
}


def load(script: Path):
    """The render as a module, with the helper scripts beside it."""
    beside = [path.stem for path in script.parent.glob("*.py")]
    for name in beside:
        sys.modules.pop(name, None)
    sys.path.insert(0, str(script.parent))
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("render_" + script.parent.parent.name.replace("-", "_"), script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
        for name in beside:
            sys.modules.pop(name, None)
    return module


def render(script: Path, target: Path, work: Path) -> str:
    """What the render says of a document folder (checked, nothing written) or of a spec file (written to a spare place)."""
    command = [str(target), "-o", str(work / "out.html")] if target.is_file() else [str(target), "--check"]
    done = subprocess.run([sys.executable, "-B", str(script), *command], capture_output=True, text=True, check=False,
                          env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    return done.stdout + done.stderr


def named(said: str) -> list[tuple[str, str]]:
    """(field, line) of every line that says a field is not read."""
    return [(found.group(1), line) for line in said.splitlines() if any(part in line for part in SAID)
            for found in [re.search(r"field '([^']*)'", line)] if found]


def misspelt(key: str, taken) -> str:
    return next(wrong for wrong in (key + key[-1], key[0] + key, key + "x") if wrong not in taken)


def places(content, free: tuple, maps: tuple, kept: set) -> list[dict]:
    """Objects to put a wrong field into: the document itself, then the first of each list of objects, nearest first.

    Left out is what the render says it does not check: what stands under a key of UNREAD_FREE or under a field that
    another skill keeps, an object that stands directly under a key of UNREAD_MAPS, and an object keyed by data.
    """
    found, queue = [], deque([(content, True, True)])
    while queue:
        value, checked, first = queue.popleft()
        if isinstance(value, list):
            queue.extend((inner, checked, index == 0) for index, inner in enumerate(value) if isinstance(inner, (dict, list)))
        elif isinstance(value, dict):
            if checked and first and value and all(isinstance(key, str) and NAME.match(key) for key in value):
                found.append(value)
            queue.extend((inner, key not in maps, first) for key, inner in value.items()
                         if key not in free and key not in kept and not key.startswith("_") and isinstance(inner, (dict, list)))
    return found


def sample(files: list[Path], source: Path, most: int = 8) -> list[Path]:
    """One file of each folder of the source, then more of the same until there are enough."""
    groups: dict[str, list[Path]] = {}
    for path in files:
        groups.setdefault(path.parent.relative_to(source).as_posix(), []).append(path)
    picked = [group[0] for group in groups.values()]
    rest = [path for group in groups.values() for path in group[1:]]
    return (picked + rest[:max(0, 3 - len(picked))])[:most]


def same_lines(scripts: list[Path]) -> list[str]:
    problems, texts = [], {}
    for script in scripts:
        text = script.read_text(encoding="utf-8")
        if START not in text or END not in text:
            problems.append(f"{script.parent.parent.name}: render_spec.py does not name the fields it does not read "
                            "(the lines between the two marks are missing; copy them from another render_spec.py)")
            continue
        texts.setdefault(text[text.index(START):text.index(END)], []).append(script.parent.parent.name)
    if len(texts) > 1:
        groups = sorted(texts.values(), key=len)
        problems.append("the lines that name unread fields differ between the renders; they are one text, kept the same in "
                        f"every render_spec.py. Different from the rest: {', '.join(name for group in groups[:-1] for name in group)}")
    return problems


def safe(skill: Path, module, example: Path, work: Path) -> list[str]:
    name, problems = skill.name, []
    known = KNOWN_UNREAD.get(name, set())
    said = named(render(skill / "scripts" / "render_spec.py", example, work))
    problems += [f"{name}: its own example gets a warning about a field: {line.strip()}" for field, line in said if field not in known]
    problems += [f"{name}: '{field}' of its example is listed in KNOWN_UNREAD and is not warned about any more; remove the entry"
                 for field in sorted(known - {field for field, _ in said})]
    if module is None:
        return problems
    for folder in sorted(SKILLS.glob("*/assets/**/source")):       # the documents of this kind in the examples of the others
        if not folder.is_dir() or folder.parent.name == "example" or KIND.get(folder.parent.name) != name:
            continue
        documents = []
        for path in sorted(folder.rglob("*.json")):
            place = path.relative_to(folder).as_posix()
            if name == "define-working-rules" and place.startswith("coding/"):
                continue
            documents.append((path.relative_to(SKILLS).as_posix(), json.loads(path.read_text(encoding="utf-8")),
                              not (name == "write-requirements-spec-html" and "/" in place)))
        problems += [f"{name}: a document of its kind in another example gets a warning: {line}"
                     for line in module.unread_fields(documents) if not any(f"'{field}'" in line for field in known)]
    seen = {"title": "A document", "requirements_seen": {"REQ-ORD-001": 2}, "code_sets_seen": {"order_status": {"codes": ["PAID"], "retired": []}},
            "design_tool": {"tool": "Figma", "file": "abc", "ids": {"page": "0:1"}, "checked": "2026-12-01"},
            "design": {"nodes": {"default": "1:2", "refused": "1:3"}, "handed_over": {"on": "2026-12-01", "by": "Kim"},
                       "updated": {"on": "2026-12-02", "by": "Kim"}},
            "built": {"state": "built", "checked": "2026-12-01", "refs": ["src/a.py"]}}
    problems += [f"{name}: a field that a script of another skill keeps in a document gets a warning: {line}"
                 for line in module.unread_fields([("source/project.json", seen, True)])]
    return problems


def works(skill: Path, module, example: Path, work: Path) -> list[str]:
    name, problems, script = skill.name, [], skill / "scripts" / "render_spec.py"
    free, maps = getattr(module, "UNREAD_FREE", ()), getattr(module, "UNREAD_MAPS", ())
    kept = module._names_read()[4] if module is not None else set()
    files = [example] if example.is_file() else sample(sorted((example / "source").rglob("*.json")), example / "source")
    tried = 0
    for path in files:
        original = path.read_text(encoding="utf-8")
        content, wrong = json.loads(original), []
        targets = places(content, free, maps, kept)
        for target in targets[:1] + [other for other in targets[1:] if other is not targets[0]][:3 if example.is_file() else 2]:
            key = next(iter(target))
            target[misspelt(key, target)] = "x"
            wrong.append(misspelt(key, [*target][:-1]))
        if not wrong:
            continue
        path.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
        said = render(script, example, work)
        path.write_text(original, encoding="utf-8")
        tried += len(wrong)
        where = path.name if example.is_file() else path.relative_to(example).as_posix()
        problems += [f"{name}: {where}: the field '{field}' was added, and the render does not say that it is not read"
                     for field in wrong if not any(f"'{field}'" in line for line in said.splitlines()
                                                   if "WARNING" in line or "ERROR" in line or any(part in line for part in SAID))]
    if tried < 3:
        problems.append(f"{name}: only {tried} wrong field(s) could be put into its example; three are tried at least")
    return problems


def documented(skill: Path, module) -> list[str]:
    name, problems = skill.name, []
    names, starts, ends = module._names_read()[:3]
    allowed = NOT_FIELDS[""] | NOT_FIELDS.get(name, set())
    for path in [skill / "SKILL.md", *sorted((skill / "references").glob("*.md"))]:
        text = path.read_text(encoding="utf-8")
        prose = re.sub(r"```.*?```", "", text, flags=re.S)
        where = path.relative_to(skill).as_posix()
        for body in re.findall(r"```json\n(.*?)```", text, flags=re.S) + re.findall(r"`([^`\n]*[{\[:][^`\n]*)`", prose):
            for attempt in (body, "{" + body + "}"):
                try:
                    parsed = json.loads(attempt)
                except ValueError:
                    continue
                problems += [f"{name}: a field that {where} gives is not read by any script: {line}"
                             for line in module.unread_fields([(where, parsed, True)])
                             if not any(field in allowed for field, _ in named(line))]
                break
        unknown = sorted({word for word in re.findall(r"`([a-z][a-z0-9_]*)`", prose)
                          if not (word in names or word in allowed or word.startswith(starts) or word.endswith(ends))})
        problems += [f"{name}: {where} gives `{word}`, and no script reads a field of that name. If it is a field, the render "
                     "must read it, or name it in UNREAD_NOTES when nothing draws it; if it is not, list it in NOT_FIELDS of this tool"
                     for word in unknown]
    return problems


def main() -> int:
    scripts = sorted(SKILLS.glob("*/scripts/render_spec.py"))
    problems, counted = same_lines(scripts), 0
    for script in scripts:
        skill = script.parent.parent
        committed = skill / "assets" / "example.json"
        if not committed.is_file():
            committed = skill / "assets" / "example"
            if not committed.is_dir():
                continue
        document = committed if committed.is_file() else committed / DOCUMENT.get(skill.name, "")
        if not document.is_file() and not (document / "source").is_dir():
            problems.append(f"{skill.name}: its example has no {document.relative_to(skill).as_posix()}/source; say in DOCUMENT of this tool "
                            "where the document of the example is")
            continue
        module = load(script)
        if not hasattr(module, "unread_fields"):
            module = None
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            copy = work / committed.name
            shutil.copytree(committed, copy) if committed.is_dir() else shutil.copy2(committed, copy)
            example = copy if copy.is_file() else copy / DOCUMENT.get(skill.name, "")
            problems += safe(skill, module, example, work)
            problems += works(skill, module, example, work)
        if module is not None:
            problems += documented(skill, module)
        counted += 1
    for problem in problems:
        print(f"ERROR: {problem}")
    if not problems:
        waiting = sum(len(fields) for fields in KNOWN_UNREAD.values())
        print(f"{counted} renders name a field they do not read, and none names a field of its example, of its references or "
              f"one another skill keeps ({waiting} field(s) of the examples are truly unread and listed in KNOWN_UNREAD)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
