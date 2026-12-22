#!/usr/bin/env python3
"""The kit is one file kept in two skills, because a skill imports nothing from another skill. They must be the same."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "skills" / name / "scripts" / "kit.py" for name in ("define-ui-design", "write-screen-design-html")]
texts = [path.read_text(encoding="utf-8") for path in FILES]
if texts[0] != texts[1]:
    sys.exit("skills/define-ui-design/scripts/kit.py and skills/write-screen-design-html/scripts/kit.py differ: change one and copy it to the other")
print("the kit is the same in both skills")

# A part of a project cannot load or run anything, cannot use a value it is not given, cannot drop what a screen needs,
# and cannot let a value of a screen through as markup.
import tempfile  # noqa: E402

sys.dont_write_bytecode = True
sys.path.insert(0, str(FILES[0].parent))
import kit  # noqa: E402

CASES = {
    '<template data-part="button"><button onclick="x()">{{{mark}}}{{label}}</button></template>': "not allowed",
    '<template data-part="button"><button>{{{mark}}}<script>1</script></button></template>': "not allowed",
    '<template data-part="card"><div style="background:url(http://x/y.png)">{{{body}}}</div></template>': "not allowed",
    '<template data-part="card"><a href="https://example.com">{{{body}}}</a></template>': "not allowed",
    '<template data-part="button"><button>{{label}}</button></template>': "leaves out",
    '<template data-part="button"><button>{{{mark}}}{{secret}}</button></template>': "is not given",
    '<template data-part="nothing"><p></p></template>': "is not a part",
    '<template data-part="card"><div>{{#title}}{{{body}}}</div></template>': "never closed",
}
for text, expected in CASES.items():
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "kit.html").write_text(text, encoding="utf-8")
        parts, errors = kit.read(Path(folder))
        if parts or not any(expected in error for error in errors):
            sys.exit(f"FAILED: this part should be refused ({expected}): {text}\n  got: {errors}")
shown = kit.part({"display": "<div>{{{value}}}</div>"}, "display", value="<img src=x onerror=alert(1)>")
if "<img" in shown:
    sys.exit("FAILED: a part let a value of the screen through as markup")
print(f"{len(CASES)} wrong parts are refused, and a value cannot pass as markup")
