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

The codes of a spec, a scenario and a case are described in `references/spec-json.md`, with the file they are written in.

## 3. Write the spec JSON

**Read `references/spec-json.md` before you write or change the spec**: every field of the file, how each text is
written so that the person who runs the test can follow it without having seen the code, and the labels.
`assets/example.json` is a complete file and `assets/example.html` what it renders to. Do not write a field from
memory.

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

The rendered HTML carries its own source, including any results saved in the browser. **Read
`references/updating.md` before you change a spec that exists**: how the source is taken out of the page, what is
kept, and how the change is recorded.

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
