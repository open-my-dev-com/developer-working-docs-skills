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
still true after every case). Name the module and the operation as the thing under test, in
`target`; the title says what is verified, in the words of the people who use it. Name
them also under `modules`, by the id of the module and the physical names of the operations:
`target` is words for the reader, and only `modules` is compared with the module design, so
that an id that does not exist is refused, the page of the module lists this specification,
and `devdocs.py untested` of `find-dev-docs` stops listing the module as tested by nothing.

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

Each case should have one reason to exist, and that reason is its title: a few words that
tell it from the case beside it. If two cases produce the same marks in every row, drop one
or add the row that tells them apart.

Do not guess expected results. When the material does not say what should happen for a case,
ask the user, naming the case code and the condition in question. A blank cell is a claim
that the statement is false for that case, so an unknown must never be left as a blank.

### Codes

The codes of a spec, a scenario and a case are described in `references/spec-json.md`, with the file they are written in.

## 3. Write the spec JSON

**Read `references/spec-json.md` before you write or change the spec**: every field of the file, how each text is
written so that the person who runs the test can follow it without having seen the code (data as structure:
an object a group, an attribute a row with its value; never a list of objects in one sentence), and the labels.
`assets/example.json` is a complete file and `assets/example.html` what it renders to. Do not write a field from
memory.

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
conditions and expectations. Errors stop the render and name the row to fix. Inside a project
with a module design, a module under `modules` that is not there or was retired, and an
operation the module does not have, are errors: a specification that tests something the
design does not hold is corrected, or the design is. After such a render the script prints
`NEXT`: render the module design once more, because the page of a module lists its
specifications only as of its own last render. Warnings (a case
with no mark in a section, a choice with several values marked for a case, a row that holds
several values in one text, a case without a title, a module id that is in `target` only) are
often real mistakes, so resolve each one or be able to say why it is intended. Do not change
the shape of the data to make a warning go away: a warning that only goes away by putting
several values into one row, or by adding a row that says something is absent, is answered
by saying why it is intended.

In a case file, a group whose rows are alternative values (a choice) is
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

The rendered HTML carries its own source, including any results saved in the browser. **Read
`references/updating.md` before you change a spec that exists**: how the source is taken out of the page, what is
kept, and how the change is recorded.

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
