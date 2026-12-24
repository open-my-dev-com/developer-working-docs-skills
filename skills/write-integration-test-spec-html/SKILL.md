---
name: write-integration-test-spec-html
description: Writes or updates an HTML integration test specification from source code, a design document, or a description. The output lists scenarios and cases, each with its purpose, preconditions, ordered steps with one or more expected results each, and cells to record the result (OK/NG), run date, and tester per expected result, which can be filled in and saved in the browser. It is saved under docs/test/integration/ together with a Markdown index and one Markdown file per case. Covers internal integration (between components of one system) and external integration (with another system). Use whenever the user asks for an integration test spec, a test scenario document, or an integration test procedure in any language, asks to add or change cases in a spec this skill produced, or asks to record test results in one. Not for unit test specs and not for writing test code.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Integration test specification (HTML)

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

`<skill-dir>` in the commands below is the folder of this skill, the one this file is in.

The main deliverable is one self-contained HTML file: a header, an overview table of all
cases, and one table per case with what the case is for, its preconditions, its steps in
order, the expected results of each step, and cells where the tester records the result, the
run date, and their name for each expected result. The page shows one case at a time: clicking a case
code in the overview or in the row of tabs switches to it, so the page stays short however
many cases there are. The tester can fill in the record cells in the browser and save the
file.

Next to it goes a Markdown companion: an index file with the case list and the change
history, and one file per case. The HTML is always written. The Markdown is written by
default and skipped only when the user says they do not need it.

You do not write the HTML or the Markdown by hand. You write a JSON description of the spec
and `scripts/render_spec.py` renders it, so your attention can go to the cases themselves.

## Workflow

1. Read the material and decide internal or external
2. Derive scenarios and cases
3. Write the spec JSON
4. Render
5. Verify, then deliver

## 1. Read the material

Read all of the code, design documents, interface definitions, and sequence descriptions the
user pointed to. Identify the components that take part, what each sends to the next, and
where the result of the whole flow can be observed (response, stored data, message, log,
state in another system).

This is one of three test levels that share one form. An integration test checks that
components work together. Whether the whole system carries a business process from start to
end, and whether it meets the non-functional requirements, belongs to
`write-system-test-spec-html`. Whether the customer accepts what was built belongs to
`write-acceptance-test-spec-html`. Do not put those cases here.

An integration test checks that components work together. Do not repeat what unit tests
already cover: a validation rule inside one function belongs in the unit spec. What belongs
here is anything that only goes wrong when two parts meet, such as a field one side sends
and the other does not read, an error one side raises and the other does not handle, or data
left half-written when the second step fails.

Write the document in the language the user asks for; if they do not say, use the language
they are writing in. Identifiers, paths, literal values, and messages stay exactly as they
appear in the source.

### Internal or external

Every spec is one of two kinds:

- **Internal**: all components are part of the system under test.
- **External**: at least one participant is a system the team does not own or deploy,
  such as a payment gateway, another company's API, or another department's system.

A flow that involves both is external. External tests need more preparation (a sandbox, test
accounts, agreed test data, sometimes a schedule with the other party), so they are planned
and run separately, and one external participant is enough to put the whole spec there.
If a flow has a large internal part worth testing without the external system, write two
specs: an internal one that stops at the boundary, and an external one for the connection.

## 2. Derive scenarios and cases

A **scenario** is one flow through the components ("Place an order"). A **case** is one run
of that flow with a specific situation and outcome ("Payment is declined").

Start from the interfaces between components and cover, for each one:

- **The normal flow** end to end, checking the result at every component it passes through,
  not only the final response.
- **Each way the receiving side can refuse**: error responses, validation failures, missing
  permission. Check that the calling side handles it and reports something sensible.
- **Failure in the middle**: the second component fails after the first has already written.
  Check that data is rolled back, compensated, or left in a state the system can recover.
- **Timing**: timeouts, retries, the same request arriving twice, responses arriving late or
  out of order. Check that nothing is processed twice.
- **Data crossing the boundary**: values at the limits of what the interface allows, optional
  fields absent, formats such as dates, encodings, and number precision.

For external specs also cover the other system being unavailable, answering slowly, and
answering with something outside the agreed format, and note in the preconditions what has
to be arranged first (sandbox settings, test accounts, test data on their side).

Do not guess expected results. When the material does not say what should happen, ask the
user, naming the scenario and the situation.

### Codes

The codes of a spec, a scenario and a case are described in `references/spec-json.md`, with the file they are written in.

## 3. Write the spec JSON

**Read `references/spec-json.md` before you write or change the spec**: every field of the file, how each text is
written so that the person who runs the test can follow it without having seen the code, and the labels.
`assets/example.json` is a complete file and `assets/example.html` what it renders to. Do not write a field from
memory.

## 4. Render

Specifications live under `docs/test/integration/` at the root of the project, one folder
per spec named after its spec code. Use another base folder only when the user names one or
the project already keeps its integration test specs somewhere else.

```bash
python3 <skill-dir>/scripts/render_spec.py spec.json --out-dir docs/test/integration
```

```text
docs/test/integration/
└── IT-ORDR/
    ├── IT-ORDR.html         the specification (always written)
    ├── IT-ORDR.md           index: links to the cases, their results, history
    └── md-case/
        ├── IT-ORDR-01.md    one file per case
        └── IT-ORDR-02.md
```

Add `--no-md` when the user does not want the Markdown. The spec JSON is a working file: keep
it outside `docs/`, since the HTML already carries a copy.

The script validates the JSON, writes the files, and prints every case with its steps.
Errors stop the render and name what to fix.

## 5. Verify

Read the printed cases against the source material. For each case: can the preconditions be
set up as written, do the steps follow in an order that works, and does each expected result
say where to look? Then check coverage: is every interface between the listed components
exercised, including at least one failure on each?

If you can view the rendered page, look at it once. Tell the user where the files are, and
about anything you had to ask about or assume.

## Updating an existing spec

The rendered HTML carries its own source, including any results saved in the browser. **Read
`references/updating.md` before you change a spec that exists**: how the source is taken out of the page, what is
kept, and how the change is recorded.

## When the customer has its own format

Some customers want this document in their own template. Before delivering, look at
`docs/formats/` (the index `docs/INDEX.md` lists the formats and the kinds of document each
applies to; this document is the kind `integration-test`).

- **A writing process applies**: write and confirm the source here as always, then make the
  customer's document by following that `process.md` step by step. Where it does not cover a
  case, do not improvise the format: settle it with the `adopt-company-format` skill, which
  adds it to the process, and then continue.
- **The customer has a format and no process exists yet**: run `adopt-company-format`
  first. It establishes the process once; this skill does not work a template out itself.
- **No company format**: the document rendered here is the deliverable.
