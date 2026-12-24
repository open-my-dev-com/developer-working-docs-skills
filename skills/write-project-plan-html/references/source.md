# The source files of the plan

Every field of `project.json`, `phases.json`, `wbs.json` and `milestones.json` with an example, and the detailed WBS. Read it before you write or change one of them.

## Contents

- project.json
- phases.json
- wbs.json
- milestones.json
- A detailed WBS

## project.json

```json
{
  "title": "Online shop: project plan",
  "lang": "en",
  "status": "draft",
  "summary": "The first, rough plan: two phases, their large tasks and effort.",
  "start": "2027-01-11",
  "estimate_basis": "Worked out with Kim in the discussion of 2026-12-08.",
  "premises": [
    "The work is done together with AI coding tools, and the effort is estimated on that footing.",
    "Two developers work on it full time."
  ],
  "not_planned": [ { "id": "REQ-ADM-002", "reason": "Moved to the next contract (meeting of 2026-12-03)." } ],
  "history": [ { "date": "2026-12-08", "summary": "First plan.", "by": "Kim" } ]
}
```

- `start`: leave it out while it is not known. The time line then counts months from the
  start ("Month 3") and fixed dates cannot be checked.
- `premises`: required. What the plan assumes, each a sentence the customer could read.
- `not_planned`: requirements left out on purpose, with the reason. Any other requirement
  without a task is reported.
- `requirements_root`, `decisions_root`: only when those documents are not under
  `docs/requirements` and `docs/decisions`.
- `labels`: label texts for a language that has no file under `labels/`.

## phases.json

```json
[
  { "key": "phase1", "name": "Phase 1: members and orders",
    "goal": "Members can sign up, order and cancel.",
    "team": [ { "role": "Backend developer", "name": "Kim", "people": 1 },
              { "role": "Frontend developer", "name": "Lee", "people": 1 } ],
    "team_basis": { "by": "Kim", "on": "2026-12-08" },
    "buffer": { "percent": 20, "reason": "Set by Kim on 2026-12-08." } }
]
```

`team_basis` takes `"provisional": true` with `revisit` for a team agreed only for now.
`decisions` lists register items the phase waits for.

Phases follow one another in the order written. `start_month` (months from the start of
the project) places a phase elsewhere, for instance to overlap with the one before.

## wbs.json

```json
[
  { "id": "W-5", "name": "Orders", "phase": "phase1", "kind": "build",
    "requirements": ["REQ-ORD-001"],
    "children": [
      { "id": "W-5-1", "name": "Ordering and payment",
        "requirements": ["REQ-ORD-001"], "after": ["W-3-1"], "decisions": ["DEC-021"],
        "estimate": { "min": 0.6, "max": 0.9,
                      "basis": "The payment provider is not chosen. The high end is for one without a test environment." } },
      { "id": "W-5-2", "name": "Order cancellation",
        "requirements": ["REQ-ORD-002"], "after": ["W-5-1"],
        "estimate": { "months": 0.3, "basis": "Half of W-5-1: the same screens, no payment call." } }
    ] }
]
```

- `id`: `W-1`, and `W-1-2`, `W-1-2-3` beneath it, joined with hyphens. An id is never reused.
- `kind`: `design`, `build`, `test`, `environment`, `management`, `release`, `other`.
  A task under another takes its `phase` and `kind` unless it gives its own.
- `requirements` for `design` and `build`; `reason` for the others.
- `estimate`: only on tasks with nothing under them. `months`, or `min` and `max`; `basis`;
  `provisional` with `revisit`.
- `people`: how many work on it at once (default 1). The task lasts effort divided by people.
- `after`: ids of tasks that must be finished first.
- `span`: `"phase"` for work done alongside everything else for the length of the phase,
  such as management. It takes nobody away from the other tasks.
- `decisions`: ids of register items the task waits for.

## milestones.json

```json
[
  { "key": "open1", "name": "Phase 1 go-live", "end_of": "phase1",
    "with": "Customer: purchasing team",
    "date": "2027-04-01", "date_basis": "Asked for at the kickoff meeting, 2026-12-03",
    "deliverables": ["Members and orders in production", "Integration test results"] }
]
```

`after` (task ids) or `end_of` (a phase) says what the milestone follows. `date` is only for
a date somebody committed to; the document shows it beside the date the plan reaches.

## A detailed WBS

Only when the user asks for it. Break a task into the tasks beneath it (three levels at
most), move the estimate down to them, and let the upper task become their sum. Keep the
ids of the first cut; they may already be cited elsewhere. If the sum differs from the
first estimate, say so and let the user decide which stands; do not adjust the parts to
match.
