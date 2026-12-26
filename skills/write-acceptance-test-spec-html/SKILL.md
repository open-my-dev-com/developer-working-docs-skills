---
name: write-acceptance-test-spec-html
description: Writes or updates HTML acceptance test (UAT) specifications, the test the customer runs to decide whether to accept what was built. One specification per requirement area, each case tied to the acceptance criteria of the requirements it lets the customer judge and written in the words of the customer's work, with the verdict of the area (accepted, accepted with conditions, not accepted) recorded with who gave it and when. An overview page lists every area with its progress and shows, for every acceptance criterion, the cases that cover it and which criteria no case covers yet. Results are recorded per expected result in the browser and earlier runs are kept. Saved under docs/test/acceptance/ with a Markdown companion. Use this skill when the user asks for an acceptance test, UAT, user acceptance test, a customer test scenario, an acceptance checklist, or wants to record a customer's results or sign-off. For tests the team runs itself use write-integration-test-spec-html or write-system-test-spec-html.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Acceptance test specification (HTML)

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

`<skill-dir>` in the commands below is the folder of this skill, the one this file is in.

The deliverables are:

- **One specification per requirement area**, a self-contained HTML file with the same form
  as the integration and system test specifications: a head, an overview of the cases, and
  one table per case with steps, expected results and cells to record the result, the date
  and the name. A Markdown companion goes next to it.
- **One overview of the whole acceptance test**, `acceptance.html` and `acceptance.md`,
  written by `scripts/acceptance.py` from the requirements and the specifications: progress
  and verdict per area, and for every acceptance criterion the cases that cover it.

You write a JSON description per area and the scripts render everything; you do not write
the HTML or the Markdown by hand.

## What an acceptance test is, and what it is not

| Level | Question | Written from | Run by |
|---|---|---|---|
| Integration (`write-integration-test-spec-html`) | Do the parts work together at each interface? | screen, API and database design | the team |
| System (`write-system-test-spec-html`) | Does the whole system do the work the processes describe, under the stated conditions? | business processes, non-functional requirements, operation scenarios | the team |
| **Acceptance (this skill)** | Does the customer accept it? | the acceptance criteria of the requirements | the customer |

Three things follow from who runs it and why:

- **The yardstick is the acceptance criteria, nothing else.** The customer agreed to them in
  the requirements. A case exists to let the customer see one or more of them hold. This
  skill does not add criteria, sharpen them or interpret them: a requirement without
  criteria, or with a criterion nobody can observe, goes back to the requirements
  (`write-requirements-spec-html`, with the question in the decision register), not into a
  test case that quietly decides it.
- **The reader is the customer.** Steps are in the words of their work, at the level of what
  they do in their job. Internal ids (requirement, screen, API, module, operation
  scenario numbers) appear only in `covers` and `verifies`, never in a step or an expected
  result; the renderer warns when one does.
- **The cases are not the integration or system cases again.** Those were written by the
  team to find faults. These are written for the customer to judge. They may check the same
  behaviour, and that is fine, but do not copy steps over: derive them from the criterion
  and the way the customer works.

The whole project is in scope, so the amount is large. That is why the test is split by
requirement area and the overview is generated: nobody keeps the coverage table by hand.

## Workflow

1. Read the requirements of the area
2. Derive the cases from the acceptance criteria
3. Write the spec JSON
4. Render the area and the overview
5. Verify, then deliver

## 1. Read the requirements of the area

Read every requirement of the area under `docs/requirements/source/<area folder>/` with its
acceptance criteria, the business processes of the area for the order in which the customer
does the work, and the screen designs for the labels the customer will see.

Leave out requirements that were retired. A requirement that is not agreed yet can be
prepared but cannot be judged: tell the user which ones those are.

If the project has no requirements documents, ask the user for the list of what the
customer agreed to accept by. Do not derive acceptance criteria from the code or the
screens: what was built is not evidence of what was agreed.

Write in the language of the customer's people who will run the test.

## 2. Derive the cases

A **scenario** is one piece of the customer's work ("Taking an order by telephone"). A
**case** is one situation in it.

- Go through the acceptance criteria of the area one by one. Each must end up covered by at
  least one case. Several criteria of the same piece of work can share a case when the
  customer would naturally see them in one go; a criterion that needs its own situation gets
  its own case.
- Order the scenarios the way the work goes, so that the result of one case can be the
  starting point of the next and the customer does not have to prepare data for each.
- Use data the customer recognises (their products, their rooms, their customer numbers),
  taken from the user or the material. Do not invent business data that looks real.
- Do not add cases for things no criterion asks for. When you notice behaviour that matters
  and no criterion covers it, tell the user; it is a gap in the requirements.

### Codes

The codes of a spec, a scenario and a case are described in `references/spec-json.md`, with the file they are written in.

## 3. Write the spec JSON

**Read `references/spec-json.md` before you write or change the spec**: every field of the file, how each text is
written so that the person who runs the test can follow it without having seen the code, and the labels.
`assets/example.json` is a complete file and `assets/example.html` what it renders to. Do not write a field from
memory.

## 4. Render

```bash
python3 <skill-dir>/scripts/render_spec.py spec.json --out-dir docs/test/acceptance
python3 <skill-dir>/scripts/acceptance.py
```

```text
docs/test/acceptance/
├── acceptance.html              overview: progress and verdict per area, criteria and their cases
├── acceptance.md
└── order(ORD)/                  one folder per requirement area, named like the area's folder
    ├── UAT-ORD.html             the specification of the area (always written)
    ├── UAT-ORD.md
    └── md-case/
        └── UAT-ORD-01.md        one file per case
```

Run `acceptance.py` after every render and every recorded result: the overview is never
edited by hand. It prints, per area, the cases and how many criteria are covered, and a
warning for each criterion no case covers and each requirement that has no criteria. With
`--check` it exits with 1 while a criterion is uncovered.

The spec JSON is a working file: keep it outside `docs/`, since the HTML carries a copy.

## 5. Verify

Read the printed cases as the customer would: can someone who knows the work, and not the
system's insides, do each step and recognise each expected result? Then read the warnings of
`acceptance.py`. An uncovered criterion needs a case or an answer from the user why not. A
requirement without criteria is reported to the user as it is; do not write criteria into
the test to make the warning go away.

Tell the user where the files are, which criteria are not covered yet, which requirements
have nothing to judge them by, and which conditions in the head you proposed yourself.

## Updating an existing spec

The rendered HTML carries its own source, including any results saved in the browser. **Read
`references/updating.md` before you change a spec that exists**: how the source is taken out of the page, what is
kept, and how the change is recorded.

## When the customer has its own format

Some customers want this document in their own template. Before delivering, look at
`docs/formats/` (the index `docs/INDEX.md` lists the formats and the kinds of document each
applies to; this document is the kind `acceptance-test`).

- **A writing process applies**: write and confirm the source here as always, then make the
  customer's document by following that `process.md` step by step. Where it does not cover a
  case, do not improvise the format: settle it with the `adopt-company-format` skill, which
  adds it to the process, and then continue.
- **The customer has a format and no process exists yet**: run `adopt-company-format`
  first. It establishes the process once; this skill does not work a template out itself.
- **No company format**: the document rendered here is the deliverable.
