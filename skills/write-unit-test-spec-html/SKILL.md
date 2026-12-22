---
name: write-unit-test-spec-html
description: Writes or updates an HTML unit test specification from source code, a design document, or a description. The output is a decision table with conditions on top, expected results below, and one column per test case (UT-XXXX-01) marked with O, saved under docs/test/unit/ together with a Markdown index and one Markdown file per case. Use whenever the user asks for a unit test spec, a test case table, or a test design document in any language, or asks to add, change, or review cases in a spec this skill produced, even if they do not mention HTML. Not for writing the test code itself.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Unit test specification (HTML)

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

`<skill-dir>` in the commands below is the folder of this skill, the one this file is in.

The main deliverable is one self-contained HTML file: a header (title, date, author, scope)
and a single table where each column is a test case and each row is one statement that is
either true (O) or false (blank) for that case.

Next to it goes a Markdown companion that reads well in a repository and in diffs: an index
file with the case list and the change history, and one file per case. The HTML is always
written. The Markdown is written by default and skipped only when the user says they do not
need it.

You do not write the HTML or the Markdown by hand. You write a small JSON description of the spec and
`scripts/render_spec.py` draws the table. The nested layout needs exact rowspans and borders,
and a script gets them right every time, so your attention can go to the cases themselves.

## Workflow

1. Read the material and settle the scope
2. Derive the test cases
3. Write the spec JSON
4. Render
5. Verify, then deliver

## 1. Read the material

Read all of the code, design document, or description the user pointed to before listing
anything. Identify the unit under test, its inputs and preconditions, and everything
observable about its result (return value, response body and headers, thrown errors, logs,
calls to collaborators, stored state).

When the unit is a module of the module design (`docs/design/modules/`), its operation is
the specification: the cases come from its `takes` (each rule and its boundary), its
`steps` (each `only_if`, both ways), its `fails` (each one reached) and its `keeps` (each
still true after every case). Name the module and the operation as the thing under test.

Include only what this specification is asked to verify. If the user wants the response body
checked and says nothing about logs, leave logs out.

Write the document in the language the user asks for; if they do not say, use the language
they are writing in. This applies to every label and sentence in the output. Identifiers,
literal values, and log messages stay exactly as they appear in the source.

## 2. Derive the test cases

Work through these in order and stop adding cases once each one is covered:

- **Branches**: every outcome of each `if`, `switch`, early return, and `catch` is reached by
  at least one case.
- **Equivalence classes**: for each input, group the values the unit treats the same way and
  take one representative per group, including the invalid groups (null, empty, wrong type,
  out of range).
- **Boundaries**: for each limit, test the value on the limit and the nearest value on each
  side.
- **Preconditions and state**: data present or absent, collaborator succeeds or fails,
  permission granted or denied.
- **Combinations**: combine inputs only when the unit's behaviour depends on the combination.
  Otherwise vary one input per case and hold the rest at a normal value, which keeps the
  number of columns readable.

Each case should have one reason to exist. If two cases produce the same marks in every row,
drop one or add the row that tells them apart.

Do not guess expected results. When the material does not say what should happen for a case,
ask the user, naming the case code and the condition in question. A blank cell is a claim
that the statement is false for that case, so an unknown must never be left as a blank.

### Codes

Every specification has a spec code, and every case code is built from it:

- **Spec code** `UT-XXXX`: `XXXX` is 1 to 4 uppercase letters or digits naming the unit under
  test (`UT-RESP`, `UT-AUTH`, `UT-CALC`). Use the code the user gives; otherwise propose one
  and mention it when you deliver. If the project already has specs, pick a code that does
  not collide with theirs.
- **Case code** `UT-XXXX-01`: the spec code plus a two digit number, starting at `01`, in the
  order the columns appear.

## 3. Write the spec JSON

See `assets/example.json` for a complete file and `assets/example.html` for what it renders to.

```json
{
  "lang": "en",
  "code": "UT-RESP",
  "title": "Name of the test",
  "date": "2026-12-07",
  "author": "",
  "updated": "",
  "updated_by": "",
  "history": [
    { "date": "2026-12-07", "author": "", "changes": ["Initial version"] }
  ],
  "summary": "One or two sentences on what is verified.",
  "cases": ["UT-RESP-01", "UT-RESP-02"],
  "conditions": [
    { "title": "Value of x", "children": [
      { "text": "2", "cases": ["UT-RESP-01"] },
      { "text": "3", "cases": ["UT-RESP-02"] }
    ]}
  ],
  "expectations": [
    { "title": "Response body", "children": [
      { "text": "The format is JSON", "cases": ["UT-RESP-01", "UT-RESP-02"] }
    ]}
  ]
}
```

- `lang`: the language code of the document (`en`, `ko`, `ja`, `fr`, `de`, `vi`, ...). Any
  language works. See "Labels" below for the fixed words of the page.
- `date` and `author` record who first wrote the spec and when: today's date in `YYYY-MM-DD`
  and the user's name if you know it. Leave `author` empty when unknown; the script prints
  the "not stated" label. Never change these two when editing.
- `updated` and `updated_by` record the latest revision. Leave both empty in a new spec (the
  script prints "none"). See "Updating an existing spec" for when to fill them.
- `history` is the change log, shown as a collapsed section between the header and the table.
  A new spec has one entry with the same date and author as above and a single change such
  as "Initial version", written in the document language.
- `conditions` hold inputs and preconditions. `expectations` hold expected results.
- A node is either a **group** (`title` and `children`) or a **row** (`text` and `cases`).
  Groups nest as deep as the data needs.
- `cases` on a row lists the case codes for which the row is true. Use `[]` only when the row
  is deliberately true for no case.
- Wrap identifiers and literal values in backticks to set them in monospace.

### Labels

The fixed words of the page (headings, column names, legend) come from a label set, so that
nothing on the page is left in a different language from the content. Label sets live in
`labels/`, one file per language code (`labels/en.json`, `labels/ko.json`, `labels/ja.json`,
and so on; list the folder to see what is available).

- If `labels/<lang>.json` exists, setting `lang` is all that is needed. A regional code falls
  back to its base language (`pt-BR` uses `labels/pt.json`); Traditional Chinese is `zh-TW`.
- For any other language, read `labels/en.json` and add a `labels` object to the spec JSON
  that translates every key in it, using the terms a test engineer writing in that language
  would use. The script refuses to render while a key is missing.
- `labels` in the spec also overrides single keys of an existing language when the user
  prefers different wording.

If the user wants a language or wording kept for future specs, tell them it can be made
permanent by adding or editing a file in `labels/` in the skill.

Rules that keep the table unambiguous:

- **A group is a heading, never a check.** "JSON" as a group only gathers the fields below it.
  If the format itself must be verified, add a separate row such as "The format is JSON".
- **One statement per row**, written as something observable: "The log `response.sent` is output",
  not "logging works". Name the real message, code or value; a placeholder such as "XXX" is
  not something a tester can look for. A long sentence is still one row.
- **Values of one input are sibling rows under a group named after the input**, and each case
  normally marks exactly one of them.
- **Every row is evaluated for every case.** If the log row is blank for a case, the spec is
  saying that the log must not be output there.

## 4. Render

Specifications live under `docs/test/unit/` at the root of the project, one folder per spec
named after its spec code. Use another base folder only when the user names one or the
project already keeps its unit test specs somewhere else.

```bash
python3 <skill-dir>/scripts/render_spec.py spec.json --out-dir docs/test/unit
```

```text
docs/test/unit/
└── UT-RESP/
    ├── UT-RESP.html          the specification (always written)
    ├── UT-RESP.md            index: links to the cases, a one-line summary of each, history
    └── md-case/
        ├── UT-RESP-01.md     one file per case: its conditions and expected results
        └── UT-RESP-02.md
```

Add `--no-md` when the user does not want the Markdown; only the HTML is written then. The
spec JSON is a working file: keep it outside `docs/`, since the HTML already carries a copy.

The script validates the JSON, writes the files, and prints each case as a list of its true
conditions and expectations. Errors stop the render and name the row to fix. Warnings (a case
with no mark in a section, an input group with zero or several values marked for a case) are
often real mistakes, so resolve each one or be able to say why it is intended.

In a case file, a group whose rows are alternative values (every case marks exactly one) is
shortened to `name: value`. Every other row is a checkbox, checked when it holds for the case
and unchecked when it must not, so a blank cell of the table is never lost.

## 5. Verify

Read the printed per-case list against the source material, one case at a time: given these
conditions, are these exactly the expected results, and is anything that should hold missing?
Then check the other direction: is every branch and boundary from step 2 covered by a case?

If you can view the rendered page (a browser or screenshot tool), look at it once to confirm
nothing is clipped. Tell the user where the files are, and about any expectation you had to
ask about or assume.

## Updating an existing spec

The rendered HTML carries its own source, so edits never start from scratch:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract docs/test/unit/UT-RESP/UT-RESP.html -o spec.json
```

Edit the JSON, then record the revision before rendering again:

- Set `updated` to today's date and `updated_by` to the person making the change (empty if
  unknown). Leave `date`, `author`, and `code` as they are.
- Add what changed to `history`, one short sentence per change, naming the case codes or rows
  affected ("Added UT-RESP-03 for x = 0"). The history is grouped by date and author: if an
  entry with today's date and the same author already exists, append to its `changes` instead
  of starting a new entry. Never edit or remove earlier entries.

Other people refer to cases by code in reviews, test code,
and bug reports, so codes must stay stable:

- New cases go at the right end with the next unused number. The table grows to the right.
- Never renumber or reorder existing cases.
- When a case is removed, its code is retired and not reused.
- When adding a row, decide its mark for every existing case, not only for the new ones.

Render into the same base folder as before. The Markdown is regenerated from the JSON, so
never edit the `.md` files by hand; a change made there is overwritten on the next render.
The file of a removed case is deleted from `md-case/` automatically. If the folder has no
Markdown because the user opted out earlier, keep using `--no-md`.

If `--extract` reports no embedded source (a file not made by this skill), rebuild the JSON by
reading the table, and confirm the result with the user before changing anything.

## When the customer has its own format

Some customers want this document in their own template. Before delivering, look at
`docs/formats/` (the index `docs/INDEX.md` lists the formats and the kinds of document each
applies to; this document is the kind `unit-test`).

- **A writing process applies**: write and confirm the source here as always, then make the
  customer's document by following that `process.md` step by step. Where it does not cover a
  case, do not improvise the format: settle it with the `adopt-company-format` skill, which
  adds it to the process, and then continue.
- **The customer has a format and no process exists yet**: run `adopt-company-format`
  first. It establishes the process once; this skill does not work a template out itself.
- **No company format**: the document rendered here is the deliverable.
