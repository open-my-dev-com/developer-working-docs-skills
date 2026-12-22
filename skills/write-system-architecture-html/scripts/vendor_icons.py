#!/usr/bin/env python3
"""Take a cloud provider's official icons from the package the user downloaded.

    python3 vendor_icons.py find  <package.zip> rds
    python3 vendor_icons.py add   docs/design/architecture <package.zip> "<entry>" --key aws-rds --vendor "Amazon Web Services"
    python3 vendor_icons.py list  docs/design/architecture

The providers allow their icons in architecture diagrams but publish them under their own
terms, so this skill carries none of them. The user downloads the official package, accepting
those terms; this script copies out only the icons the design uses, unchanged, into
<root>/icons, and the document credits the provider. Nothing is fetched from the network.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

KEY = re.compile(r"^[a-z][a-z0-9-]*$")
LIMIT = 200_000


def unsafe(data: bytes) -> str:
    """Why this SVG must not be put into a document, or an empty string."""
    if len(data) > LIMIT:
        return f"larger than {LIMIT // 1000} KB"
    if b"<!ENTITY" in data or b"<!DOCTYPE" in data and b"[" in data.split(b"<!DOCTYPE", 1)[1].split(b">", 1)[0]:
        return "declares entities"
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError as error:
        return f"not well-formed ({error})"
    if root.tag.rsplit("}", 1)[-1] != "svg":
        return "not an SVG"
    for element in root.iter():
        tag = element.tag.rsplit("}", 1)[-1].lower()
        if tag in ("script", "foreignobject", "iframe", "object", "embed", "audio", "video", "animate", "set"):
            return f"holds <{tag}>"
        for name, value in element.attrib.items():
            name = name.rsplit("}", 1)[-1].lower()
            if name.startswith("on"):
                return f"holds the event attribute {name}"
            if name == "href" and not value.startswith("#"):
                return "refers to something outside the file"
            if "url(" in value and not re.fullmatch(r"(?:[^u]|u(?!rl\())*(?:url\(\s*['\"]?#[^)]*\)(?:[^u]|u(?!rl\())*)*", value):
                return "refers to something outside the file"
            if "javascript:" in value.lower():
                return "holds a script URL"
        if tag == "style" and re.search(r"@import|url\(\s*['\"]?(?!#)", element.text or ""):
            return "its style refers to something outside the file"
    return ""


def find(args) -> None:
    words = [word.lower() for word in args.words]
    with zipfile.ZipFile(args.package) as package:
        names = [name for name in package.namelist()
                 if name.lower().endswith(".svg") and not name.startswith("__MACOSX")
                 and all(word in name.lower() for word in words)]
    for name in sorted(names, key=lambda name: (len(name), name))[:40]:
        print(name)
    if not names:
        print("no SVG in the package matches every word", file=sys.stderr)


def add(args) -> None:
    if not KEY.match(args.key):
        sys.exit("ERROR: --key is lowercase letters, digits and hyphens, starting with a letter")
    with zipfile.ZipFile(args.package) as package:
        try:
            data = package.read(args.entry)
        except KeyError:
            sys.exit(f"ERROR: the package has no entry '{args.entry}'; list entries with 'find'")
    reason = unsafe(data)
    if reason:
        sys.exit(f"ERROR: {args.entry} is not used: it {reason}")
    folder = Path(args.root) / "icons"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{args.key}.svg").write_bytes(data)
    index_path = folder / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.is_file() else {}
    index[args.key] = {"vendor": args.vendor, "package": Path(args.package).name, "entry": args.entry,
                       "added_on": datetime.date.today().isoformat()}
    index_path.write_text(json.dumps(dict(sorted(index.items())), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f'added; use it as "icon": "pack:{args.key}"')


def show(args) -> None:
    index_path = Path(args.root) / "icons" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.is_file() else {}
    for key, entry in index.items():
        print(f"pack:{key}\t{entry.get('vendor', '')}\t{entry.get('package', '')}\t{entry.get('entry', '')}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    finder = commands.add_parser("find", help="list the SVG entries of a package whose path holds every word")
    finder.add_argument("package")
    finder.add_argument("words", nargs="+")
    finder.set_defaults(run=find)
    adder = commands.add_parser("add", help="copy one icon of a package into <root>/icons")
    adder.add_argument("root")
    adder.add_argument("package")
    adder.add_argument("entry")
    adder.add_argument("--key", required=True)
    adder.add_argument("--vendor", required=True, help="the owner of the icon, as it is to be credited")
    adder.set_defaults(run=add)
    lister = commands.add_parser("list", help="list the icons already taken")
    lister.add_argument("root")
    lister.set_defaults(run=show)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
