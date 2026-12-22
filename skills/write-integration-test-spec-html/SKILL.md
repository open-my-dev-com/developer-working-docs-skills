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

- **Spec code** `IT-XXXX`: `XXXX` is 1 to 4 uppercase letters or digits naming the flow
  (`IT-ORDR`, `IT-AUTH`). Use the code the user gives; otherwise propose one and mention it
  when you deliver.
- **Case code**: the spec code plus a two digit number, starting at `01`, numbered through
  the whole spec in document order (not restarting in each scenario).

Teams differ on whether the code should also show internal or external, so this is a
setting rather than a fixed rule:

| `code_marker` | Internal | External | Where it is common |
|---|---|---|---|
| `none` (default) | `IT-ORDR` | `IT-ORDR` | The kind is shown in the header only |
| `suffix` | `ITA-ORDR` | `ITB-ORDR` | Japanese projects (ITa / ITb) |
| `prefix` | `CIT-ORDR` | `SIT-ORDR` | ISTQB terms: component / system integration testing |

Decide it once per project, in this order:

1. If `docs/test/integration/` already holds specs, use the style their codes show.
2. If the user has said which they want, use that.
3. Otherwise ask once, before writing the first spec: plain `IT`, a mark after `IT`, or a
   mark before `IT`, showing the examples above. If they have no preference, use `none`.

The marks themselves can be replaced with `code_marks`, for example
`{"internal": "I", "external": "E"}` with `suffix` gives `ITI-ORDR` and `ITE-ORDR`. Each mark
is 1 or 2 uppercase letters or digits. Keep one style for the whole project.

## 3. Write the spec JSON

See `assets/example.json` for a complete file and `assets/example.html` for what it renders to.

```json
{
  "lang": "en",
  "kind": "external",
  "code_marker": "none",
  "code": "IT-ORDR",
  "title": "Order placement with payment gateway",
  "date": "2026-12-07",
  "author": "",
  "updated": "",
  "updated_by": "",
  "history": [
    { "date": "2026-12-07", "author": "", "changes": ["Initial version"] }
  ],
  "summary": "One or two sentences on what is verified.",
  "targets": ["Order API", "Inventory service", "Payment client"],
  "external_systems": ["Payment gateway (sandbox)"],
  "scenarios": [
    { "title": "Place an order",
      "description": "Checks that stock and money move together: both the reservation and the charge happen, or neither does.",
      "verifies": ["SCR-ORD-030"],
      "cases": [
        { "code": "IT-ORDR-01",
          "title": "Payment succeeds",
          "purpose": "The normal path: stock is reserved and the card is charged exactly once.",
          "verifies": ["REQ-ORD-001", "API-ORD-021"],
          "preconditions": ["Product `P-100` has 5 units in stock"],
          "steps": [
            { "action": "Click the cart icon.",
              "checks": [] },
            { "action": "Click [Checkout].",
              "checks": [] },
            { "action": "On the Checkout screen enter:\n[Card number] `4111 1111 1111 1111`\nThen click [Place order].",
              "checks": [
                { "expected": "The Order complete screen appears.",
                  "result": "", "executed_on": "", "executed_by": "" },
                { "expected": "The screen shows an order number.",
                  "result": "", "executed_on": "", "executed_by": "" }
              ] }
          ] }
      ]}
  ]
}
```

- `kind`: `internal` or `external`.
- `code_marker`: `none`, `suffix`, or `prefix` as decided above; optional `code_marks` to
  replace the default marks. The script checks that `code` matches the kind and the style.
- `targets`: the components of the system under test that take part, two or more.
- `external_systems`: the outside systems involved. Required for external, empty for internal.
- `date`, `author`: who first wrote the spec and when. Never change them when editing.
- `updated`, `updated_by`, `history`: the revision record. A new spec leaves the first two
  empty and has one history entry such as "Initial version" in the document language.
- Wrap identifiers and literal values in backticks to set them in monospace.
- `scope`, `environment`, `entry_criteria`, `exit_criteria`: optional lists of sentences shown
  in the head of the document. Use them when the spec has something to say there, for
  example what has to be finished before these cases can be run. Write only what the material
  or the user states.
- A check may carry `target` (a value that must be reached, with its unit and the condition
  it holds under) and `measured` (what the run gave). Use it when the expected result is a
  number, such as a time limit on an interface; the tester enters the measured value next to
  the result.

Rules for scenarios and cases:

- **A scenario's `description` says what the scenario is there to verify**, in one or two
  sentences: the risk or the property, not a restatement of the title. A reader should be
  able to tell from it why these cases exist.
- **A case's `purpose` says what this one run adds**: the situation it puts the flow in and
  what must hold. Optional, but write it whenever the title alone does not make it obvious.
- **`verifies` names what the case is there to show**: the ids of the requirements
  (`REQ-...`), screens (`SCR-...`) and APIs (`API-...`) it checks. On a scenario it holds for
  every case of it; a case adds its own. In a project that keeps these documents under
  `docs/`, every case names at least one requirement, the renderer refuses an id that does
  not exist or was retired, and the document shows each as its name with the id behind it.
  Take the ids from the documents the case was written from; do not attach a requirement
  because its title sounds close. A case you cannot tie to a requirement is either checking
  something nobody asked for or points at a requirement that is missing: tell the user.
  This is what lets `find-dev-docs` say which cases to look at again when a requirement
  changes (`devdocs.py impact REQ-...`) and which requirements no case names
  (`devdocs.py untested`).

- **Preconditions state what must be true before step 1**, concretely enough to set up and
  to check: which account is logged in, what a named screen shows, what data exists.
  `Product P-100 shows In stock: 5 on the admin Inventory screen`, not "stock exists".
  What holds for every case of a scenario goes once into the scenario's own `preconditions`;
  each case then shows it in front of its own, so a case can still be run alone.
- **A step is one action; its `checks` are everything to verify after that action.** Each
  check is one observation with its own result, so that when one of three things is wrong
  the record shows which. Do not fold several observations into one `expected` sentence, and
  do not invent steps like "look at the same screen" just to hold another check.
- A step that only prepares the next one has an empty `checks` list, but every case needs at
  least one check.

### Writing steps a tester can follow

The person running the test may never have seen the code. Write each step so that they can
do it without asking anyone.

- **Go through the screen whenever there is one.** If the flow has a user interface, the
  tester acts on the screen and checks the result on a screen: the page that appears, a
  message, a value in a list, another screen that shows the stored state (an order history,
  an admin page). This is how the integration is really used, and it needs no special tools.
- **Use something else only for what no screen shows**: a log line, a row in a table, a
  message on a queue, a call to an API that has no screen in front of it. Then give the exact
  command, query, or request to run and what to look for in its output, and say in the step
  that no screen shows it.
- **Name the screen and how to reach it**: the menu path or the URL, the first time a screen
  appears in a case.
- **Name every field with the value to enter and every button to click**, using the labels
  exactly as the screen shows them, in square brackets: enter `2` in [Quantity] and click
  [Add to cart]. Give real values, never "a valid card number".
- **One action per step.** Filling in one form and submitting it is one step; list the
  fields on separate lines (use a line break in the text) so they are easy to follow.
- **State each expected result as what appears where**: the screen that opens, the exact
  message text, the field and the value it shows. When the result has to be looked up
  somewhere else (another screen, a mailbox, a log), make that lookup its own step.

Take screen names, field labels, button labels, and message texts from the UI code, the
screen design, or the user. Do not invent them: a tester looking for a button that is
labelled differently will stop. If you cannot find a label, ask.
- Leave each check's `result`, `executed_on`, and `executed_by` empty when writing a spec.
  They are filled in when the test is run.
- Write every title, description, purpose, precondition, step, and expected result in the
  document language. Only identifiers and literal values stay as they are in the source.

### Labels

The fixed words of the page come from `labels/<lang>.json`. If a file exists for the language
(list the folder; a regional code such as `pt-BR` falls back to `pt`), setting `lang` is all
that is needed. For any other language, read `labels/en.json` and add a `labels` object to
the spec JSON that translates every key; the script refuses to render while one is missing.
`labels` in the spec also overrides single keys when the user prefers different wording.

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

The rendered HTML carries its own source, including any results saved in the browser, so
always start from the file in the folder rather than from an older JSON:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract docs/test/integration/IT-ORDR/IT-ORDR.html -o spec.json
```

Edit the JSON, then render into the same base folder. The Markdown is regenerated, so never
edit the `.md` files by hand. If the folder has no Markdown because the user opted out
earlier, keep using `--no-md`.

**Changing the specification** (cases, steps, expected results):

- Set `updated` and `updated_by`, and add what changed to `history`, one short sentence per
  change, naming the case codes. The history is grouped by date and author: if an entry with
  today's date and the same author exists, append to its `changes`. Never edit or remove
  earlier entries.
- New cases take the next unused number, wherever in the document they are placed. Never
  renumber existing cases. A removed case's code is retired and not reused.
- When a step or one of its expected results changes, clear the `result`, `executed_on`, and
  `executed_by` of the checks it affects: a result recorded against the old wording no
  longer says anything.

**Recording a test run**

The tester can record a run without you: in the browser, each expected result has a result
selector, a date field, and a name field, and the Save button writes the file
(on browsers that cannot write in place, it downloads a copy to put back in the folder).
After that the Markdown is out of date. When the user says they saved results in the HTML,
bring the folder back in step with it:

```bash
python3 <skill-dir>/scripts/render_spec.py --sync docs/test/integration/IT-ORDR/IT-ORDR.html
```

When the user instead tells you the results:

- Set each check's `result` to `OK` or `NG`, with `executed_on` and `executed_by`. A case
  shows OK when every check is OK, NG when any check is NG, and not run otherwise. The
  overview shows the latest run date and everyone who recorded a check.
- Record only what the user reports. Never fill in a result yourself.

Either way, recording results is not a change to the specification: do not touch `updated`,
`updated_by`, or `history`.

**Running the test again (another round)**

A test is run more than once: after a fix, and again before a release to see that nothing
that worked has stopped working. The record of the earlier run is evidence and must not be
overwritten. Before a new run starts:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract docs/test/integration/IT-ORDR/IT-ORDR.html -o spec.json
python3 <skill-dir>/scripts/render_spec.py spec.json --new-round
python3 <skill-dir>/scripts/render_spec.py spec.json --out-dir docs/test/integration
```

`--new-round` moves every recorded result, with its date, tester and measured value, into
the `earlier` list of its check and empties the record. The page shows the current run in
the record cells and the earlier runs folded under each expected result. Start a new round
only when the user says a new run begins; a single case repeated after a fix inside the same
run is recorded by changing its result. Never edit or remove an entry of `earlier`.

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
