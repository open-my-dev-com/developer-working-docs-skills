#!/usr/bin/env python3
"""Keep the writing processes of company formats in order.

    python3 formats.py new <id> --kind screen --customer "Acme" [--lang ko] [--root DIR]
    python3 formats.py check docs/formats/<id>
    python3 formats.py list [--root DIR]
    python3 formats.py read <template.xlsx|.docx> [--out FILE]   what is where in a template

A writing process is docs/formats/<id>/process.md: how a document is written in one customer's
format. This script creates the file with its sections, checks that one is complete, lists the
formats of a project, and lists what is where in a template so that the process can name
exact places. It writes no template: the process is written by the
adopt-company-format skill together with the user, and documents are made by following it.
Standard library only.
"""
from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

FORMATS = Path("docs") / "formats"
LOCAL = Path("docs") / "local" / "formats"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
KINDS = ("requirements", "process", "architecture", "database", "codes", "rules", "coding-rules", "ui", "screen", "environment", "operation", "api", "plan", "unit-test", "integration-test", "system-test", "acceptance-test", "other")
STATES = ("draft", "trial", "agreed")
SECTIONS = ("overview", "method", "parts", "asked", "unplaced", "order", "check", "change", "open", "history")
NEEDED = ("overview", "method", "parts", "order", "check")      # must hold something once the process is tried
IDENT = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MARK = re.compile(r"^<!-- section: ([a-z]+) -->\s*$", re.M)


def fail(errors: list[str]) -> None:
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    sys.exit(1)


def head_of(text: str) -> tuple[dict, str]:
    """The key: value lines between the first two --- lines, and the rest."""
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        return {}, text
    block, body = text[4:].split("\n---\n", 1)
    head = {}
    for line in block.splitlines():
        if ":" in line and not line.lstrip().startswith("#"):
            key, value = line.split(":", 1)
            head[key.strip()] = value.strip()
    return head, body


def sections_of(body: str) -> dict[str, str]:
    found = list(MARK.finditer(body))
    return {match.group(1): body[match.end():found[index + 1].start() if index + 1 < len(found) else len(body)]
            for index, match in enumerate(found)}


def written(text: str) -> bool:
    """Whether a section holds more than its heading and the hint the skeleton came with."""
    lines = [line.strip() for line in text.splitlines()]
    return any(line and not line.startswith("#") and not (line.startswith("_") and line.endswith("_")) for line in lines)


def svn_ignores(root: Path, path: Path) -> tuple[Path | None, bool]:
    """In a Subversion working copy: its top, and whether Subversion ignores `path` (an svn:ignore pattern on a folder above it).

    (None, False) when `root` is in no working copy. A working copy that cannot be asked counts as not ignoring.
    """
    def svn(*args: str):
        try:
            return subprocess.run(["svn", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, check=False)
        except (OSError, subprocess.SubprocessError):
            return None

    found = svn("info", "--show-item", "wc-root")
    if found is None or found.returncode != 0 or not found.stdout.strip():
        marked = next((up for up in [root, *root.parents] if (up / ".svn").is_dir()), None)
        return marked, False
    top = Path(found.stdout.strip()).resolve()
    here, child = (root / path).resolve(), None
    while here == top or top in here.parents:
        if here.exists():
            state = svn("status", "--no-ignore", "--depth", "empty", str(here))
            first = state.stdout[:1] if state is not None and state.stdout else ""
            if first == "I":
                return top, True
            if first == "?":
                return top, False
            if state is not None and "W155010" not in (state.stderr or ""):      # under version control
                if child is None:
                    return top, False
                patterns = svn("propget", "svn:ignore", str(here))
                return top, any(fnmatch.fnmatch(child, pattern) for pattern in (patterns.stdout.split() if patterns is not None and patterns.returncode == 0 else []))
        child, here = here.name, here.parent
    return top, False


def ignored(root: Path, path: Path) -> bool:
    try:
        return subprocess.run(["git", "-C", str(root), "check-ignore", "-q", str(path)], capture_output=True, check=False).returncode == 0
    except OSError:
        return False


def exposed(project: Path, place: Path) -> bool:
    """Whether version control would pick up a private path: git does not ignore it, or Subversion does not."""
    if (project / ".git").exists():
        return not ignored(project, place)
    copy, kept_out = svn_ignores(project, place)
    return copy is not None and not kept_out


def project_of(folder: Path) -> Path:
    here = folder.resolve()
    for up in (here, *here.parents):
        if (up / "docs").is_dir() and here.is_relative_to(up / "docs"):
            return up
    return here.parent.parent.parent


def cmd_new(args) -> None:
    root = Path(args.root)
    if not IDENT.match(args.id):
        fail([f"'{args.id}': an id is short and lowercase, letters, digits and hyphens (acme-screen)"])
    kinds = [kind.strip() for kind in args.kind.split(",") if kind.strip()]
    wrong = [kind for kind in kinds if kind not in KINDS]
    if wrong or not kinds:
        fail([f"--kind is one or more of {', '.join(KINDS)}; got {', '.join(wrong) or 'nothing'}"])
    folder = root / FORMATS / args.id
    target = folder / "process.md"
    if target.exists():
        fail([f"{target} exists already: a format is adopted once and revised afterwards, not started again"])
    skeleton = ASSETS / f"process.{args.lang}.md"
    if not skeleton.is_file():
        skeleton = ASSETS / "process.en.md"
    text = (skeleton.read_text(encoding="utf-8").replace("{id}", args.id).replace("{customer}", args.customer)
            .replace("{kinds}", ", ".join(kinds)).replace("{today}", date.today().isoformat()))
    (folder / "template").mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"created {target}")
    print(f"put what was received into {folder / 'template'}/ (or, when it must not be committed, into {root / LOCAL / args.id / 'template'}/ "
          "and set 'template' in the head of process.md to that folder)")


def check(folder: Path) -> tuple[dict, list[str], list[str]]:
    errors, warnings = [], []
    target = folder / "process.md"
    if not target.is_file():
        return {}, [f"{target} is missing; create it with: formats.py new <id> --kind ..."], []
    head, body = head_of(target.read_text(encoding="utf-8"))
    for key in ("id", "customer", "applies_to", "template", "state"):
        if not head.get(key):
            errors.append(f"{target}: the head needs '{key}'")
    if head.get("id") and head["id"] != folder.name:
        errors.append(f"{target}: 'id' is {head['id']} but the folder is {folder.name}")
    kinds = [kind.strip() for kind in (head.get("applies_to") or "").split(",") if kind.strip()]
    wrong = [kind for kind in kinds if kind not in KINDS]
    if wrong:
        errors.append(f"{target}: 'applies_to' has {', '.join(wrong)}; it is one or more of {', '.join(KINDS)}")
    state = head.get("state")
    if state and state not in STATES:
        errors.append(f"{target}: 'state' is one of {', '.join(STATES)}")
    if state == "agreed" and not (head.get("agreed_by") and DATE.match(head.get("agreed_on") or "")):
        errors.append(f"{target}: agreed, but 'agreed_by' and 'agreed_on' (YYYY-MM-DD) do not say who agreed and when")
    parts = sections_of(body)
    for name in SECTIONS:
        if name not in parts:
            errors.append(f"{target}: the section marked '<!-- section: {name} -->' is missing")
    if state in ("trial", "agreed"):
        for name in NEEDED:
            if name in parts and not written(parts[name]):
                errors.append(f"{target}: section '{name}' is still empty; a process is tried only when it says what to do")
    if state == "agreed" and written(parts.get("open", "")):
        warnings.append(f"{target}: agreed, but 'open' still lists points; say for each how documents are written until it is settled")
    project = project_of(folder)
    if head.get("template"):
        place = project / head["template"]
        if not place.exists():
            errors.append(f"{target}: 'template' names {head['template']}, which does not exist")
        elif place.is_dir() and not any(path.is_file() for path in place.rglob("*")):
            (errors if state in ("trial", "agreed") else warnings).append(f"{target}: {head['template']} holds no file yet")
        elif LOCAL.as_posix() in Path(head["template"]).as_posix() and exposed(project, place):
            errors.append(f"{place} is not ignored by version control: what must not be committed is kept under docs/local/, which .gitignore "
                          "(or, in Subversion, the property svn:ignore on docs/) must list. The setup of init-dev-docs does that")
    return head, errors, warnings


def cmd_check(args) -> None:
    head, errors, warnings = check(Path(args.folder))
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    print(f"{head['id']}: {head['state']}, applies to {head['applies_to']}")


def cmd_list(args) -> None:
    base = Path(args.root) / FORMATS
    found = sorted(path.parent for path in base.glob("*/process.md")) if base.is_dir() else []
    if not found:
        print("no company format has been adopted (docs/formats/ is empty)")
        return
    for folder in found:
        head, errors, _ = check(folder)
        note = f"  ({len(errors)} problem{'s' if len(errors) != 1 else ''}: run check)" if errors else ""
        print(f"{head.get('id', folder.name):<24} {head.get('state', '?'):<7} {head.get('applies_to', '?'):<28} "
              f"{head.get('customer', '')}  {(folder / 'process.md').as_posix()}{note}")


# --- Reading a template -----------------------------------------------------------------------
# Only reading: what is where in the file, so that the process can name exact places. Nothing here
# writes a workbook or a document.

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "p": "http://schemas.openxmlformats.org/package/2006/relationships",
      "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
      "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def col_name(index: int) -> str:
    name = ""
    while index >= 0:
        name = chr(ord("A") + index % 26) + name
        index = index // 26 - 1
    return name


def col_index(ref: str) -> int:
    value = 0
    for letter in re.match(r"[A-Z]+", ref).group(0):
        value = value * 26 + ord(letter) - 64
    return value - 1


def rels_of(archive, part: str) -> dict[str, str]:
    """Relationship id -> the part it points to, for one part of the package."""
    import posixpath
    import xml.etree.ElementTree as ET
    folder, name = posixpath.split(part)
    path = posixpath.join(folder, "_rels", name + ".rels")
    if path not in archive.namelist():
        return {}
    return {rel.get("Id"): posixpath.normpath(posixpath.join(folder, rel.get("Target"))) if not rel.get("Target").startswith("/")
            else rel.get("Target").lstrip("/") for rel in ET.fromstring(archive.read(path)).findall("p:Relationship", NS)}


def ranges(numbers: list[int]) -> str:
    """7, 8, 9, 12 -> '7-9, 12'."""
    out, start, last = [], None, None
    for number in sorted(numbers):
        if start is None:
            start = last = number
        elif number == last + 1:
            last = number
        else:
            out.append(f"{start}-{last}" if last > start else str(start))
            start = last = number
    if start is not None:
        out.append(f"{start}-{last}" if last > start else str(start))
    return ", ".join(out)


def read_xlsx(path: Path) -> list[str]:
    import xml.etree.ElementTree as ET
    import zipfile
    out = []
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = ["".join(node.text or "" for node in item.iter("{%s}t" % NS["m"]))
                      for item in ET.fromstring(archive.read("xl/sharedStrings.xml")).findall("m:si", NS)]
        book = ET.fromstring(archive.read("xl/workbook.xml"))
        targets = rels_of(archive, "xl/workbook.xml")
        notes = []
        if any(name.endswith("vbaProject.bin") for name in names):
            notes.append("has macros")
        guard = book.find("m:workbookProtection", NS)
        if guard is not None and guard.get("lockStructure") in ("1", "true"):
            notes.append("the workbook structure is protected")
        defined = [(node.get("name"), node.text) for node in book.findall("m:definedNames/m:definedName", NS)]
        out.append(f"# {path.name}" + (f"  ({'; '.join(notes)})" if notes else ""))
        if defined:
            out += ["", "Defined names: " + "; ".join(f"{name} = {text}" for name, text in defined)]
        for sheet in book.findall("m:sheets/m:sheet", NS):
            part = targets.get(sheet.get(REL + "id"))
            if not part or part not in names:
                continue
            root = ET.fromstring(archive.read(part))
            state = f", {sheet.get('state')}" if sheet.get("state") not in (None, "visible") else ""
            protected = ", protected" if root.find("m:sheetProtection", NS) is not None else ""
            dimension = root.find("m:dimension", NS)
            out += ["", f"## Sheet: {sheet.get('name')}  (used range {dimension.get('ref') if dimension is not None else '?'}{state}{protected})"]
            merged = [node.get("ref") for node in root.findall("m:mergeCells/m:mergeCell", NS)]
            covered = {}
            for ref in merged:
                first, last = ref.split(":")
                for row in range(int(re.sub(r"[A-Z]+", "", first)), int(re.sub(r"[A-Z]+", "", last)) + 1):
                    for col in range(col_index(first), col_index(last) + 1):
                        covered[f"{col_name(col)}{row}"] = ref
            texts, formulas, empty = [], [], {}
            for row in root.findall("m:sheetData/m:row", NS):
                for cell in row.findall("m:c", NS):
                    ref = cell.get("r")
                    value = cell.find("m:v", NS)
                    if cell.find("m:f", NS) is not None:
                        formulas.append(f"{ref}: ={cell.find('m:f', NS).text or '(shared)'}")
                        continue
                    if cell.get("t") == "s" and value is not None:
                        text = shared[int(value.text)]
                    elif cell.get("t") == "inlineStr":
                        text = "".join(node.text or "" for node in cell.iter("{%s}t" % NS["m"]))
                    else:
                        text = value.text if value is not None else ""
                    if text.strip():
                        place = covered.get(ref, ref)
                        texts.append(f"{place}: {text.strip()}")
                    elif cell.get("s") not in (None, "0") and covered.get(ref, ref).split(":")[0] == ref:
                        empty.setdefault(int(row.get("r")), []).append(covered.get(ref, ref))
            if texts:
                out += ["", "Text in the template (place: text):"] + [f"- {entry}" for entry in texts]
            # Rows of empty, formatted cells that repeat: where a table or a box is waiting to be filled.
            blocks: dict[tuple, list[int]] = {}
            boxes = []
            for number, cells in empty.items():
                shape = tuple(re.sub(r"\d+", "", cell) for cell in cells)
                if len(cells) >= 3 and not any(":" in cell and re.sub(r"[A-Z]+", "", cell.split(":")[0]) != re.sub(r"[A-Z]+", "", cell.split(":")[1]) for cell in cells):
                    blocks.setdefault(shape, []).append(number)
                else:
                    boxes += cells
            if blocks:
                out += ["", "Empty formatted rows (a table to fill; columns, then rows):"]
                out += [f"- columns {', '.join(shape)}: rows {ranges(rows)} ({len(rows)} rows)" for shape, rows in blocks.items()]
            if boxes:
                out += ["", "Empty formatted boxes: " + ", ".join(boxes)]
            if formulas:
                out += ["", "Formulas (do not overwrite):"] + [f"- {entry}" for entry in formulas]
            checks = root.findall("m:dataValidations/m:dataValidation", NS)
            if checks:
                out += ["", "Cells with a choice list or input rule: " + ", ".join(node.get("sqref") or "" for node in checks)]
            drawing = root.find("m:drawing", NS)
            if drawing is not None:
                target = rels_of(archive, part).get(drawing.get(REL + "id"))
                if target in names:
                    found = []
                    for anchor in ET.fromstring(archive.read(target)):
                        start = anchor.find("xdr:from", NS)
                        where = f"{col_name(int(start.find('xdr:col', NS).text))}{int(start.find('xdr:row', NS).text) + 1}" if start is not None else "?"
                        kind = "picture" if anchor.find("xdr:pic", NS) is not None else "shape" if anchor.find("xdr:sp", NS) is not None else "object"
                        name = next((node.get("name") for node in anchor.iter("{%s}cNvPr" % NS["xdr"])), "")
                        found.append(f"{kind} at {where}" + (f" ({name})" if name else ""))
                    out += ["", "Pictures and shapes (lost by tools that do not keep drawings): " + "; ".join(found)]
            setup = root.find("m:pageSetup", NS)
            if setup is not None and setup.get("orientation"):
                out += ["", f"Page: {setup.get('orientation')}" + (f", fit to {setup.get('fitToWidth')} page(s) wide" if setup.get("fitToWidth") else "")]
    return out


def read_docx(path: Path) -> list[str]:
    import xml.etree.ElementTree as ET
    import zipfile
    w = "{%s}" % NS["w"]
    out = [f"# {path.name}", ""]
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        styles = {}
        if "word/styles.xml" in names:
            for style in ET.fromstring(archive.read("word/styles.xml")).findall("w:style", NS):
                name = style.find("w:name", NS)
                styles[style.get(w + "styleId")] = name.get(w + "val") if name is not None else style.get(w + "styleId")
        parts = [name for name in names if re.match(r"word/(header|footer)\d*\.xml$", name)]
        body = ET.fromstring(archive.read("word/document.xml")).find("w:body", NS)
        text_of = lambda node: "".join(piece.text or "" for piece in node.iter(w + "t")).strip()
        number = tables = 0
        for node in body:
            if node.tag == w + "p":
                number += 1
                style = node.find("w:pPr/w:pStyle", NS)
                name = styles.get(style.get(w + "val"), style.get(w + "val")) if style is not None else ""
                text = text_of(node)
                if text or name.lower().startswith("heading"):
                    out.append(f"- paragraph {number}" + (f" [{name}]" if name else "") + f": {text or '(empty)'}")
            elif node.tag == w + "tbl":
                tables += 1
                rows = node.findall("w:tr", NS)
                out.append(f"- table {tables}: {len(rows)} rows")
                for index, row in enumerate(rows, 1):
                    cells = [text_of(cell) or "(empty)" for cell in row.findall("w:tc", NS)]
                    out.append(f"    row {index}: " + " | ".join(cells))
        for name in sorted(parts):
            text = " ".join("".join(piece.text or "" for piece in ET.fromstring(archive.read(name)).iter(w + "t")).split())
            if text:
                out.append(f"- {Path(name).stem}: {text}")
    return out


def cmd_read(args) -> None:
    path = Path(args.file)
    if not path.is_file():
        fail([f"{path} does not exist"])
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xlsm", ".xltx", ".xltm"):
        lines = read_xlsx(path)
    elif suffix in (".docx", ".dotx"):
        lines = read_docx(path)
    else:
        fail([f"{path.name}: this command reads .xlsx and .docx. For another type (.xls, .doc, .hwp, .pdf), ask for the file saved as "
              ".xlsx or .docx, or read it with a tool of this environment that can open it"])
    text = "\n".join(lines) + "\n"
    if args.out:
        if Path(args.out).exists() and Path(args.out).suffix.lower() in (".xlsx", ".docx", ".xls", ".doc"):
            fail([f"{args.out}: --out takes a new text file, for example under .ai/tmp/; it would overwrite this document"])
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        sys.stdout.write(text)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="start the writing process of a format")
    new.add_argument("id")
    new.add_argument("--kind", required=True, help="the kind(s) of document, comma-separated: " + ", ".join(KINDS))
    new.add_argument("--customer", required=True, help="whose format it is")
    new.add_argument("--lang", default="en", help="the language of the process: en, ko or ja")
    new.add_argument("--root", default=".", help="the project folder")
    new.set_defaults(run=cmd_new)
    one = commands.add_parser("check", help="check that a writing process is complete")
    one.add_argument("folder", help="docs/formats/<id>")
    one.set_defaults(run=cmd_check)
    every = commands.add_parser("list", help="the formats of the project and what each applies to")
    every.add_argument("--root", default=".", help="the project folder")
    every.set_defaults(run=cmd_list)
    look = commands.add_parser("read", help="what is where in a template (.xlsx, .docx): text, merged boxes, empty rows, pictures")
    look.add_argument("file")
    look.add_argument("--out", help="write the listing to this file instead of printing it")
    look.set_defaults(run=cmd_read)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
