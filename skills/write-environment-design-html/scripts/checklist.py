#!/usr/bin/env python3
"""Start the checklist of a resource type from the provider's own documentation.

    python3 checklist.py from-doc <page.md> --type aws_db_instance --ref <URL> --version 6.9.0 [--out types/]
    python3 checklist.py show docs/design/environment/source/types/aws_db_instance.json

A type checklist lists every argument a kind of resource has, so that a design can be checked for
having answered each one. `from-doc` reads the "Argument Reference" of a Terraform provider's
documentation page (the Markdown source of the page, as published in the provider's repository) and
writes the checklist: each argument with whether it is required, what the page says about it and the
default the page states. It marks as security-relevant the arguments whose name or description is
about who can reach or use the resource, encryption, exposure, logging or protection from loss; that
marking is a first pass and is reviewed by a person. Nothing is taken from memory: what is not on
the page is not in the checklist.

For a platform or tool without such pages, write the checklist by hand from its reference, in the
same form, and give the reference in 'source'. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

BULLET = re.compile(r"^\s*[*-]\s+`([A-Za-z0-9_]+)`\s*[-:]?\s*(?:\(([^)]*)\))?\s*(.*)$")
HEADING = re.compile(r"^(#{2,4})\s+(.*?)\s*$")
DEFAULT = re.compile(r"(?:Defaults? (?:to|is|value is)|Default:)\s+`?([^`.;,\n]+)`?", re.I)
SECURITY_KEY = re.compile(
    r"(security_group|ingress|egress|cidr|public|encrypt|kms|iam|role|policy|principal|password|secret|token|certificate|ssl|tls|"
    r"auth|acl|logging|logs?_|audit|deletion_protection|backup|retention|final_snapshot|versioning|mfa|privileged|readonly|"
    r"read_only|execute_command|user)", re.I)
SECURITY_ABOUT = re.compile(r"(security group|encrypt|publicly|public access|IAM |password|certificate|audit|deletion protection)", re.I)


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def clean(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)         # links -> their text
    return " ".join(text.replace("**", "").split())


def parse(text: str) -> tuple[list[dict], dict[str, list[dict]]]:
    """The arguments of the resource, and the fields of each nested block, from one documentation page."""
    lines = text.splitlines()
    start = next((index for index, line in enumerate(lines) if re.match(r"^##\s+Argument(s)? Reference", line)), None)
    if start is None:
        fail("the page has no '## Argument Reference' section")
    top: list[dict] = []
    blocks: dict[str, list[dict]] = {}
    current, mode = top, None
    for line in lines[start + 1:]:
        heading = HEADING.match(line)
        if heading:
            if len(heading.group(1)) == 2:
                break                                              # the next chapter (Attribute Reference, Import, ...)
            name = heading.group(2).strip("` ").split()[0].strip("`").lower()
            name = re.sub(r"[^a-z0-9_]", "", name)
            current = blocks.setdefault(name, [])
            mode = None
            continue
        lowered = line.lower()
        if "arguments are required" in lowered or "argument is required" in lowered:
            mode = True
        elif "arguments are optional" in lowered or "argument is optional" in lowered:
            mode = False
        bullet = BULLET.match(line)
        if not bullet:
            continue
        key, flags, about = bullet.group(1), (bullet.group(2) or ""), clean(bullet.group(3))
        low = flags.lower()
        conditional = low.startswith("required") and re.search(r"\b(if|unless|when|for|only)\b", low)
        required = (low.startswith("required") and not conditional) if flags else bool(mode)
        indent = len(line) - len(line.lstrip())
        target = current
        if indent >= 2 and current:                                  # a bullet under a bullet: a field of that argument
            target = current[-1].setdefault("fields", [])
        if any(entry["key"] == key for entry in target):
            continue
        entry = {"key": key, "required": required, "about": about}
        if conditional:
            entry["condition"] = flags
        found = DEFAULT.search(about)
        if found:
            entry["default"] = found.group(1).strip()
        if "deprecated" in flags.lower() or about.lower().startswith("**deprecated") or "deprecated" in about.lower()[:40]:
            entry["deprecated"] = True
        if SECURITY_KEY.search(key) or SECURITY_ABOUT.search(about[:120]):
            entry["security"] = True
        target.append(entry)
    for entry in top:
        if entry["key"] in blocks:
            entry["fields"] = blocks.pop(entry["key"])
    return top, blocks


def cmd_from_doc(args) -> None:
    page = Path(args.page)
    if not page.is_file():
        fail(f"{page} does not exist: save the Markdown source of the documentation page first")
    arguments, loose = parse(page.read_text(encoding="utf-8"))
    if not arguments:
        fail("no argument found in the Argument Reference; check that the file is the Markdown source of the page")
    # Blocks documented under their own heading but used inside another block: attach where a field of that name exists.
    def attach(entries: list[dict]) -> None:
        for entry in entries:
            if "fields" not in entry and entry["key"] in loose:
                entry["fields"] = loose.pop(entry["key"])
            if entry.get("fields"):
                attach(entry["fields"])
    attach(arguments)
    data = {"type": args.type, "name": args.name or args.type, "tool": args.tool,
            "source": {"ref": args.ref, "version": args.version, "on": args.on or date.today().isoformat()},
            "arguments": arguments}
    if loose:
        data["other_blocks"] = loose
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        target = Path(args.out) / f"{args.type}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        marked = [entry["key"] for entry in arguments if entry.get("security")]
        print(f"wrote {target}: {len(arguments)} arguments, {sum(1 for entry in arguments if entry['required'])} required, "
              f"{len(marked)} marked security-relevant (review the marking): {', '.join(marked)}")
    else:
        sys.stdout.write(text)


def cmd_show(args) -> None:
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    print(f"{data.get('type')}  ({(data.get('source') or {}).get('ref')}, {(data.get('source') or {}).get('on')})")
    for entry in data.get("arguments") or []:
        flags = ", ".join(flag for flag, on in (("required", entry.get("required")), ("security", entry.get("security")),
                                                ("deprecated", entry.get("deprecated"))) if on)
        print(f"  {entry['key']:<40} {flags:<22} default: {entry.get('default', '')}")
        for field in entry.get("fields") or []:
            print(f"      {field['key']:<36} {'required' if field.get('required') else ''}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    doc = commands.add_parser("from-doc", help="write a type checklist from a provider documentation page")
    doc.add_argument("page", help="the Markdown source of the page")
    doc.add_argument("--type", required=True, help="the resource type, as the tool names it (aws_db_instance)")
    doc.add_argument("--name", help="what the type is called in the document")
    doc.add_argument("--tool", default="Terraform", help="the tool whose documentation this is")
    doc.add_argument("--ref", required=True, help="the address of the page that was read")
    doc.add_argument("--version", required=True, help="the version of the provider or platform the page belongs to")
    doc.add_argument("--on", help="the day it was read (default: today)")
    doc.add_argument("--out", help="the types folder to write into; without it the checklist is printed")
    doc.set_defaults(run=cmd_from_doc)
    show = commands.add_parser("show", help="list the arguments of a type checklist")
    show.add_argument("file")
    show.set_defaults(run=cmd_show)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
