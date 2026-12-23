#!/usr/bin/env python3
"""Write the overview of the acceptance test: docs/test/acceptance/acceptance.html and acceptance.md.

It reads the acceptance criteria of every requirement in force (docs/requirements/source) and the
acceptance specifications under docs/test/acceptance/, and shows per requirement area how far the test is
and, for every acceptance criterion, the cases that show it with their results. A criterion no case
covers is listed; nothing here is written by hand.

Usage:
    python acceptance.py [--root <project folder>]      write the overview
    python acceptance.py --check                        write it, and exit with 1 when a criterion has no case

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True                  # leave no cache files in the plugin's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_spec as rs  # noqa: E402

OUT_OF_FORCE = ("retired", "removed", "rejected", "withdrawn", "void")


def find_root(start: Path) -> Path | None:
    here = start.resolve()
    for folder in [here, *here.parents][:8]:
        if (folder / "docs" / "requirements" / "source").is_dir():
            return folder
    return None


def read_json(path: Path, fallback):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fallback


def collect(root: Path) -> tuple[list[dict], list[str]]:
    """One entry per requirement area: its requirements with criteria, its specification, and who covers what."""
    source = root / "docs" / "requirements" / "source"
    areas, notes = [], []
    listed = read_json(source / "areas.json", [])
    names = {str(item.get("code")): str(item.get("name") or "") for item in listed if isinstance(item, dict)}
    order = [str(item.get("code")) for item in listed if isinstance(item, dict)]
    folders = {}
    for path in source.iterdir():
        match = rs.re.search(r"\(([A-Z0-9]{2,4})\)$", path.name)
        if path.is_dir() and match:
            folders[match.group(1)] = path
    covered: dict[tuple[str, int], list[dict]] = {}
    specs = {}
    base = root / "docs" / "test" / "acceptance"
    for path in sorted(base.glob("*/UAT-*.html")) if base.is_dir() else []:
        spec = json.loads(rs.extract(path))
        code = str(spec.get("code"))
        specs[code.split("-", 1)[-1]] = {"spec": spec, "path": path.relative_to(base).as_posix()}
        for _, case in rs.all_cases(spec):
            for entry in case.get("covers") or []:
                for number in entry.get("criteria") or []:
                    covered.setdefault((str(entry.get("requirement")), number), []).append(
                        {"code": case["code"], "result": rs.case_result(case), "path": path.relative_to(base).as_posix()})
    for code in order + sorted(set(folders) - set(order)):
        if code not in folders:
            continue
        requirements = []
        for path in sorted(folders[code].rglob("REQ-*.json")):      # a requirement may lie in a group, a subfolder of its area
            item = read_json(path, {})
            if not item.get("id") or item.get("status") in OUT_OF_FORCE:
                continue
            criteria = [entry.get("text") if isinstance(entry, dict) else str(entry) for entry in item.get("acceptance") or []]
            requirements.append({"id": item["id"], "title": str(item.get("title") or ""), "status": str(item.get("status") or ""),
                                 "criteria": [{"number": number, "text": text, "cases": covered.get((item["id"], number), [])}
                                              for number, text in enumerate(criteria, 1)]})
        found = specs.get(code)
        cases = [case for _, case in rs.all_cases(found["spec"])] if found else []
        results = [rs.case_result(case) for case in cases]
        every = [criterion for requirement in requirements for criterion in requirement["criteria"]]
        areas.append({"code": code, "name": names.get(code) or folders[code].name, "spec": found, "requirements": requirements,
                      "cases": len(cases), "ok": results.count("OK"), "ng": results.count("NG"),
                      "criteria": len(every), "covered": sum(1 for criterion in every if criterion["cases"])})
        for requirement in requirements:
            if not requirement["criteria"]:
                notes.append(f"{requirement['id']}: has no acceptance criteria, so there is nothing to judge it by. "
                             "Settle them in the requirements first; do not make them up in a test case")
            for criterion in requirement["criteria"]:
                if not criterion["cases"]:
                    notes.append(f"{requirement['id']} criterion {criterion['number']}: no acceptance case covers it")
    return areas, notes


def verdict(area: dict, labels: dict) -> str:
    if not area["spec"]:
        return labels["uat_no_spec"]
    return rs.signoff_text(area["spec"]["spec"], labels) or labels["uat_pending"]


def render_html(areas: list[dict], labels: dict, lang: str, title: str) -> str:
    esc = html.escape
    rows = []
    for area in areas:
        spec = (f'<a href="{esc(area["spec"]["path"])}">{esc(area["spec"]["spec"]["code"])}</a>' if area["spec"]
                else f'<span class="empty">{esc(labels["uat_no_spec"])}</span>')
        rows.append(f'<tr><td>{esc(area["name"])} ({esc(area["code"])})</td><td>{spec}</td><td class="num">{area["cases"]}</td>'
                    f'<td class="num">{area["ok"]}</td><td class="num">{area["ng"]}</td><td class="num">{area["cases"] - area["ok"] - area["ng"]}</td>'
                    f'<td class="num">{area["covered"]} / {area["criteria"]}</td><td>{esc(verdict(area, labels))}</td></tr>')
    blocks = []
    for area in areas:
        body = []
        for requirement in area["requirements"]:
            span = max(len(requirement["criteria"]), 1)
            head = f'<td rowspan="{span}">{esc(requirement["title"])} ({esc(requirement["id"])})</td>'
            if not requirement["criteria"]:
                body.append(f'<tr>{head}<td class="empty" colspan="2">{esc(labels["none"])}</td></tr>')
            for index, criterion in enumerate(requirement["criteria"]):
                cases = "<br>".join(f'<a href="{esc(case["path"])}">{esc(case["code"])}</a> {rs.result_html(case["result"]) if case["result"] else esc(labels["not_run"])}'
                                    for case in criterion["cases"]) or f'<b class="gap">{esc(labels["uat_no_case"])}</b>'
                body.append(f'<tr>{head if index == 0 else ""}<td>{criterion["number"]}. {rs.inline(criterion["text"])}</td><td>{cases}</td></tr>')
        if body:
            blocks.append(f'<h3>{esc(area["name"])} ({esc(area["code"])})</h3><div class="table-wrap"><table><thead><tr>'
                          f'<th>{esc(labels["uat_requirement"])}</th><th>{esc(labels["uat_criterion"])}</th><th>{esc(labels["cases"])}</th>'
                          f'</tr></thead><tbody>{"".join(body)}</tbody></table></div>')
    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(labels["uat_index"])} {esc(title)}</title>
<style>{rs.CSS}
td.num{{text-align:right; white-space:nowrap}}
b.gap{{color:#b42318}}
h3{{margin:20px 0 8px; font-size:15px}}
</style>
</head>
<body>
<main class="sheet">
<p class="kind">{esc(labels["uat_index"])}</p>
<h1>{esc(title)}</h1>
<h2>{esc(labels["uat_progress"])}</h2>
<div class="table-wrap"><table><thead><tr>
<th>{esc(labels["uat_area"])}</th><th>{esc(labels["uat_spec"])}</th><th>{esc(labels["cases"])}</th><th>OK</th><th>NG</th><th>{esc(labels["not_run"])}</th>
<th>{esc(labels["uat_covered"])}</th><th>{esc(labels["uat_verdict"])}</th>
</tr></thead><tbody>
{"".join(rows)}
</tbody></table></div>
<h2>{esc(labels["uat_matrix"])}</h2>
{"".join(blocks)}
</main>
</body>
</html>
"""


def render_md(areas: list[dict], labels: dict, title: str) -> str:
    cell = rs.md_cell
    lines = [f"# {labels['uat_index']}: {title}", "", f"[{labels['html_version']}](acceptance.html)", "", f"## {labels['uat_progress']}", "",
             f"| {labels['uat_area']} | {labels['uat_spec']} | {labels['cases']} | OK | NG | {labels['not_run']} | {labels['uat_covered']} | {labels['uat_verdict']} |",
             "|---|---|--:|--:|--:|--:|--:|---|"]
    for area in areas:
        spec = f"[{area['spec']['spec']['code']}]({area['spec']['path'][:-5].replace(' ', '%20')}.md)" if area["spec"] else labels["uat_no_spec"]
        lines.append(f"| {cell(area['name'])} ({area['code']}) | {spec} | {area['cases']} | {area['ok']} | {area['ng']} | {area['cases'] - area['ok'] - area['ng']} "
                     f"| {area['covered']} / {area['criteria']} | {cell(verdict(area, labels))} |")
    lines += ["", f"## {labels['uat_matrix']}", ""]
    for area in areas:
        if not area["requirements"]:
            continue
        lines += [f"### {area['name']} ({area['code']})", "", f"| {labels['uat_requirement']} | {labels['uat_criterion']} | {labels['cases']} |", "|---|---|---|"]
        for requirement in area["requirements"]:
            for criterion in requirement["criteria"] or [None]:
                if criterion is None:
                    lines.append(f"| {cell(requirement['title'])} ({requirement['id']}) | {labels['none']} | |")
                    continue
                cases = "<br>".join(f"{case['code']} {case['result'] or labels['not_run']}" for case in criterion["cases"]) or f"**{labels['uat_no_case']}**"
                lines.append(f"| {cell(requirement['title'])} ({requirement['id']}) | {criterion['number']}. {cell(criterion['text'])} | {cases} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="the project folder, or a folder inside it")
    parser.add_argument("--check", action="store_true", help="exit with 1 when an acceptance criterion has no case")
    args = parser.parse_args()
    root = find_root(args.root)
    if root is None:
        rs.fail([f"{args.root}: no docs/requirements/source here or above. The overview is built from the acceptance criteria of the requirements"])
    project = read_json(root / "docs" / "requirements" / "source" / "project.json", {})
    lang = str(project.get("lang") or "en")
    labels = rs.load_labels(lang)
    if labels is None:
        rs.fail([f"no labels for language {lang!r}: add labels/{lang}.json to this skill, with every key of labels/en.json"])
    areas, notes = collect(root)
    out = root / "docs" / "test" / "acceptance"
    out.mkdir(parents=True, exist_ok=True)
    title = str(project.get("title") or "")
    (out / "acceptance.html").write_text(render_html(areas, labels, lang, title), encoding="utf-8")
    (out / "acceptance.md").write_text(render_md(areas, labels, title), encoding="utf-8")
    print(f"wrote {out / 'acceptance.html'}")
    print(f"wrote {out / 'acceptance.md'}")
    for area in areas:
        print(f"{area['code']}: cases {area['cases']} (OK {area['ok']}, NG {area['ng']}), criteria covered {area['covered']} of {area['criteria']}"
              + ("" if area["spec"] else ", no specification"))
    for note in notes:
        print(f"WARNING: {note}")
    if args.check and notes:
        sys.exit(1)


if __name__ == "__main__":
    main()
