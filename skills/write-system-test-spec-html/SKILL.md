---
name: write-system-test-spec-html
description: Writes or updates an HTML system test specification, the test of the whole system after its parts were integrated. Cases follow the business processes from start to end through the screens, and check the non-functional requirements with a target and a measured value (response time and load, recovery by carrying out the operation scenarios, compatibility, access by role). The head of the document states what is covered, the environment, and the entry and exit conditions. Results (OK/NG, date, tester, measured value) are recorded per expected result in the browser, and the results of earlier runs are kept when the test is run again. Saved under docs/test/system/ with a Markdown companion. Use this skill when the user asks for a system test, an end-to-end test of a business flow, or a performance, load, recovery or permission test. For the connection between components use write-integration-test-spec-html; for the customer's own judgement use write-acceptance-test-spec-html.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# System test specification (HTML)

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

`<skill-dir>` in the commands below is the folder of this skill, the one this file is in.

The deliverable is one self-contained HTML file with the same form as the integration test
specification: a head, an overview table of all cases, and one table per case with its
purpose, preconditions, steps, the expected results of each step, and cells where the tester
records the result, the run date and their name. Next to it goes a Markdown companion (an
index and one file per case). You write a JSON description and `scripts/render_spec.py`
renders it; you do not write the HTML or the Markdown by hand.

## What a system test is, and what it is not

Three test levels share this form and differ in what they ask:

| Level | Question | Written from | Run by |
|---|---|---|---|
| Integration (`write-integration-test-spec-html`) | Do the parts work together at each interface? | screen, API and database design | the team |
| **System (this skill)** | Does the whole system do the work the business processes describe, under the conditions the requirements state? | business processes, non-functional requirements, operation scenarios | the team |
| Acceptance (`write-acceptance-test-spec-html`) | Does the customer accept it? | the acceptance criteria of the requirements | the customer |

A system test does not repeat the integration cases. One interface refusing one request is
an integration case. Here a case starts where the work starts and ends where it ends, across
every screen, role and component it passes, and the non-functional cases put the whole
system under the conditions the requirements name.

## Workflow

1. Read the basis
2. Derive the cases
3. Write the spec JSON
4. Render
5. Verify, then deliver

## 1. Read the basis

Read, in a project that keeps its documents under `docs/`:

- **Business processes** (`docs/processes/`): each process, its steps, who does them and
  what state the work is in after each one. Every process in scope gets a scenario.
- **Non-functional requirements** (requirements with a quality category in
  `docs/requirements/`): each value they state (a time, a volume, a number of users at once,
  an availability, a recovery time) becomes a target.
- **Operation scenarios** (`docs/design/operation/`): each scenario that describes a
  recovery is carried out once as a test.
- **Environment design** (`docs/design/environment/`): which environment the test runs in.

In a project without these documents, read what the user points to. A target that no
requirement or user states does not exist: do not take a common value such as "3 seconds"
from general knowledge. Ask, naming the screen or the operation, and send what has to be
decided to the decision register (`track-decisions`) when the project keeps one.

Write the document in the language the user asks for; if they do not say, use the language
they are writing in. Identifiers, paths, literal values and messages stay as in the source.

## 2. Derive the cases

A **scenario** is one process or one quality under test. A **case** is one run of it.

**Business flow cases**, one scenario per business process:

- The normal course from the first step to the last, changing role where the process
  changes hands, checking the state the process names after each step.
- Each branch the process itself describes (a rejection, a cancellation, a correction).
- The course over time where the process has one: something happening the next day, at a
  cut-off time, at the end of the month, by a scheduled job.

**Non-functional cases**, in the same specification, one scenario per quality:

| Quality | What the case does | What it records |
|---|---|---|
| Response time and load | Runs the stated operation with the stated data volume and number of users, with the exact command or tool setting | `target` from the requirement, `measured` from the run |
| Recovery | Causes the failure the operation scenario is written for, then follows that scenario step by step and nothing else | time until service is back against the target; whether every step could be done as written |
| Compatibility | Runs one business flow case on each browser, device or version the requirements list | one check per item of the list |
| Access by role | For each role, opens what it must not open, on the screen and by entering the address directly | what is shown instead |

Do not copy the steps of an operation scenario into the case: name the scenario and tell
the tester to follow it. The test then also shows whether the scenario itself is usable. A
step of the scenario that could not be done as written is an NG result of this test and a
finding against the operation design.

Qualities the requirements do not mention get no case. Say so when you deliver instead of
inventing one.

### Codes

- **Spec code** `ST-XXXX`: `XXXX` is 1 to 4 uppercase letters or digits naming the business
  area or the flow (`ST-ORD`). Use the code the user gives; otherwise propose one.
- **Case code**: the spec code plus a two digit number from `01`, through the whole spec.

## 3. Write the spec JSON

See `assets/example.json` for a complete file and `assets/example.html` for what it renders to.

```json
{
  "lang": "en",
  "code": "ST-ORD",
  "title": "Order handling from order entry to shipment",
  "date": "2026-12-11",
  "author": "",
  "updated": "",
  "updated_by": "",
  "history": [ { "date": "2026-12-11", "author": "", "changes": ["Initial version"] } ],
  "summary": "One or two sentences on what is verified.",
  "scope": ["What is tested.", "Not included: what another specification covers, by name."],
  "environment": ["Which environment.", "What data, in what volume."],
  "entry_criteria": ["What has to be finished before this test starts."],
  "exit_criteria": ["What has to hold for this test to count as finished."],
  "scenarios": [
    { "title": "Response time",
      "description": "Checks the response time the requirements state, at the data volume of the first year.",
      "verifies": ["REQ-ORD-010"],
      "cases": [
        { "code": "ST-ORD-02",
          "title": "Order list with 50,000 orders",
          "purpose": "The screen used most often stays within the agreed time at full volume.",
          "preconditions": ["50,000 orders are loaded"],
          "steps": [
            { "action": "Run `k6 run --vus 20 --duration 5m order-list.js` and read `p(95)`.",
              "checks": [
                { "expected": "The 95th percentile of the response time is within the target.",
                  "target": "`p(95)` 2 seconds or less with 20 users at once",
                  "measured": "",
                  "result": "", "executed_on": "", "executed_by": "" }
              ] }
          ] }
      ]}
  ]
}
```

- `scope`, `environment` and `exit_criteria` are required, `entry_criteria` is expected.
  They replace a separate test plan: a reader learns from the head of the document what this
  test covers, where it runs, when it may start and when it is done. In `scope`, name what
  is left to the integration and acceptance specifications so that nothing is assumed to be
  covered twice or not at all. Take entry and exit conditions from the user or the project
  plan; propose them when nobody has stated them, and say that they are your proposal.
- `verifies` on a scenario or a case names what it shows: business processes (`BP-...`),
  requirements (`REQ-...`), operation scenarios (`S-...`), screens and APIs. The renderer
  refuses an id that does not exist or was retired and shows each as its name with the id
  behind it. Every case names at least one requirement or sits in a scenario that does.
- A check with a number to reach carries `target`: the value, its unit and the condition it
  holds under, as the requirement states it. `measured` stays empty until the test is run.
  A check without a number has neither.
- `date`, `author`: who first wrote the spec and when. Never change them when editing.
- Leave `result`, `executed_on`, `executed_by` and `measured` empty when writing a spec.
- Wrap identifiers and literal values in backticks.

Rules for scenarios and cases:

- A scenario's `description` says what it is there to verify, not a restatement of the title.
- Preconditions state what must be true before step 1, concretely enough to set up and to
  check. What holds for every case of a scenario goes into the scenario's `preconditions`.
- A step is one action; its `checks` are everything to verify after it, one observation
  each. Every case needs at least one check.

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

Specifications live under `docs/test/system/`, one folder per spec named after its code.

```bash
python3 <skill-dir>/scripts/render_spec.py spec.json --out-dir docs/test/system
```

```text
docs/test/system/
└── ST-ORD/
    ├── ST-ORD.html          the specification (always written)
    ├── ST-ORD.md            index: head, links to the cases, their results, history
    └── md-case/
        └── ST-ORD-01.md     one file per case
```

Add `--no-md` when the user does not want the Markdown. The spec JSON is a working file: keep
it outside `docs/`, since the HTML already carries a copy. Errors stop the render and name
what to fix.

## 5. Verify

Read the printed cases against the basis. Is every business process in scope run from its
first step to its last? Does every value a non-functional requirement states appear as a
target, with the same number and unit? Does every recovery scenario have a case? Then run
`devdocs.py untested` of `find-dev-docs` when the project has it and go through the
requirements no case names with the user.

Tell the user where the files are, which targets or conditions you proposed yourself, and
which qualities have no case because no requirement states them.

## Updating an existing spec

The rendered HTML carries its own source, including any results saved in the browser, so
always start from the file in the folder rather than from an older JSON:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract docs/test/system/ST-ORD/ST-ORD.html -o spec.json
```

Edit the JSON, then render into the same base folder. The Markdown is regenerated, so never
edit the `.md` files by hand.

**Changing the specification** (cases, steps, expected results):

- Set `updated` and `updated_by`, and add what changed to `history`, one short sentence per
  change, naming the case codes. If an entry with today's date and the same author exists,
  append to its `changes`. Never edit or remove earlier entries.
- New cases take the next unused number, wherever in the document they are placed. Never
  renumber existing cases. A removed case's code is retired and not reused.
- When a step or one of its expected results changes, clear the `result`, `executed_on`,
  `executed_by` and `measured` of the checks it affects: a result recorded against the old
  wording no longer says anything.

**Recording a test run**

The tester can record a run without you: in the browser, each expected result has a result
selector, a date field and a name field (and a field for the measured value where a target
is set), and the Save button writes the file (on browsers that cannot write in place, it
downloads a copy to put back in the folder). After that the Markdown is out of date. When
the user says results were saved in the HTML, bring the folder back in step with it:

```bash
python3 <skill-dir>/scripts/render_spec.py --sync docs/test/system/ST-ORD/ST-ORD.html
```

When the user instead tells you the results, set each check's `result` to `OK` or `NG` with
`executed_on` and `executed_by`. Record only what the user reports. Never fill in a result
yourself. Recording results is not a change to the specification: do not touch `updated`,
`updated_by`, or `history`.

**Running the test again (another round)**

A test is run more than once: after a fix, and again before a release to see that nothing
that worked has stopped working. The record of the earlier run is evidence and must not be
overwritten. Before a new run starts:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract docs/test/system/ST-ORD/ST-ORD.html -o spec.json
python3 <skill-dir>/scripts/render_spec.py spec.json --new-round
python3 <skill-dir>/scripts/render_spec.py spec.json --out-dir docs/test/system
```

`--new-round` moves every recorded result, with its date, tester and measured value, into
the `earlier` list of its check and empties the record. The page shows the current run in
the record cells and the earlier runs folded under each expected result. Start a new round
only when the user says a new run begins; a single case repeated after a fix inside the same
run is recorded by changing its result. Never edit or remove an entry of `earlier`.

## When the customer has its own format

Some customers want this document in their own template. Before delivering, look at
`docs/formats/` (the index `docs/INDEX.md` lists the formats and the kinds of document each
applies to; this document is the kind `system-test`).

- **A writing process applies**: write and confirm the source here as always, then make the
  customer's document by following that `process.md` step by step. Where it does not cover a
  case, do not improvise the format: settle it with the `adopt-company-format` skill, which
  adds it to the process, and then continue.
- **The customer has a format and no process exists yet**: run `adopt-company-format`
  first. It establishes the process once; this skill does not work a template out itself.
- **No company format**: the document rendered here is the deliverable.
