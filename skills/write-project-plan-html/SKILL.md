---
name: write-project-plan-html
description: Writes the first, rough plan of a project under docs/plan/, from the requirements, the design documents and a conversation with the user, and renders it to a self-contained HTML document with a Gantt chart plus Markdown. Covers the phases (phase 1, phase 2) and which requirements each delivers, a first-cut WBS of large tasks that each say what they are based on, effort in person-months with totals per phase, a visible buffer, the people assumed, milestones with the dates somebody committed to, and a schedule worked out from all of that. Estimates are proposals with a recorded basis; where nobody is sure they are settled provisionally in conversation and marked for a later look. Use whenever the user asks for a schedule, a WBS, a Gantt chart, milestones, an effort or person-month estimate, a phase split, or wants to know whether a date can be met. A task may be broken down further when the user wants a detailed WBS. Not for tracking daily progress or issues, and not for writing the requirements or the design.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Project plan

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

One source under `docs/plan/source/`, one generated document: `plan.html` and `plan.md`.
The source holds the phases, the tasks with their effort, and the milestones. The dates are
not written by hand; the renderer works them out from effort, people and order, so that a
change to one task moves everything after it.

This is the plan made at the start of a project: the expected schedule in broad strokes and
a first WBS. Once the project runs, the team may keep its day-to-day schedule wherever it
likes. This skill does not send anything to such a tool and does not read from one. When
the user wants the detailed WBS here as well, the same tasks are broken down further (see
"A detailed WBS").

The document has five tabs: overview, schedule (the Gantt chart with the milestones on the
same time line; the tasks under a task fold away), WBS, milestones, open points and
traceability.

## What the plan rests on

Nothing is in the plan because projects usually have it.

- **A design or build task** names the requirements it delivers. Work that no requirement
  asks for is a proposal for the decision register (`track-decisions`), not a task.
- **Any other task** (management, environments, test, release) says in `reason` why this
  project needs it. Ask the user which of these the project has; do not add a standard set.
- **An estimate** has a `basis`: who said it, what it was compared with, or how it was
  worked out in the conversation. When the estimates were all made in one sitting, say
  that once in `estimate_basis` of `project.json`; a task then gives a `basis` only where
  its number rests on something more (what it was compared with, what makes it unsure).
  Do not copy one sentence onto every task.
- **The team**, the start date and any fixed date have a basis too: who said so, and when.
  A file is not a basis. What you read in `AGENTS.md` or `CLAUDE.md` is where you start;
  the user confirms it, and the plan records the person and the date.

## How the effort is estimated

Read `references/estimating.md` before you estimate or change an estimate: the unit, what an estimate rests on and how
it is recorded, the buffer as one visible line per phase, and how the people of a phase turn effort into time.
No estimate is made smaller to fit a date.

## Workflow

1. **Read.** `AGENTS.md` or `CLAUDE.md` for the team, the start date and fixed dates, to be
   confirmed with the user. The
   requirements (`docs/requirements/`), and whichever of the process, architecture and
   database documents exist. The waiting items of the decision register.
2. **Phases.** If the requirements carry a `phase`, use it. If not, ask the user how the
   work is split and what must exist at the end of each phase, then write the `phase` on
   the requirements with the requirements skill, so that both documents agree.
3. **Tasks.** Go through the requirements of a phase and group them into large tasks, a
   handful per phase, each a thing someone could call done. Then ask which work outside the
   requirements this project has.
4. **Order.** Write `after` only where one task truly needs another finished. Leave the
   rest to the renderer.
5. **Estimate** each task as `references/estimating.md` describes, one at a time, with the user.
6. **Milestones.** Ask which dates were promised to whom, and what has to be there on that
   day. A milestone follows tasks or the end of a phase; a promised date goes in `date`.
7. **Render and look.** Run the renderer and read its warnings: a requirement no task
   delivers, a task in another phase than its requirement, a milestone the plan reaches
   after its fixed date. Show the user the result. A late milestone is not yours to fix by
   shrinking estimates; put the choices to the user (fewer requirements in the phase, more
   people, a later date) and register the question if the customer has to answer.
8. **Confirm.** Set `status` to `confirmed` with `confirmed_by` and `confirmed_on` only when
   the user says so and nothing the plan points to still waits in the register.

When something changes later (a requirement moves to another phase, an estimate is looked
at again, people join), change the source, add a line to `history`, and render again.

## The source

```
docs/plan/
├── source/
│   ├── project.json
│   ├── phases.json
│   ├── wbs.json
│   └── milestones.json
├── plan.html        generated
└── plan.md          generated
```

**Before you write or change a file of the source, read `references/source.md`**: every field of `project.json`,
`phases.json`, `wbs.json` and `milestones.json` with an example, and the detailed WBS, which is written only when the
user asks for it. Do not write a field from memory.

## Render

```
python3 scripts/render_spec.py docs/plan            # plan.html and plan.md
python3 scripts/render_spec.py docs/plan --check    # validate only
```

Python 3, standard library only. Errors stop the rendering and say what to fix; warnings
are for the user to hear about. `assets/example/` holds a complete source with its output.

## When the requirements do not say enough

Cutting the work into tasks and estimating them shows what the requirements leave out: a requirement too vague to size ("refunds" with no word on partial refunds), no acceptance criteria to say when a task is done, a phase nobody assigned. That is normal: some gaps only show when the work is done in earnest. Going back
is part of the work, not a failure of it, and it follows one path so that nothing is
decided in the wrong place:

1. **Stop on that point.** Do not settle it here as a matter of planning; what must be
   true whichever way it is done here is a requirement. Go on with the parts that do not
   depend on it.
2. **Have it settled as a requirement.** A requirements conversation with
   `discuss-requirements`, saying which place raised it (the task, such as `W-5-1`), then reflected with
   `write-requirements-spec-html`. This skill never edits `docs/requirements/`.
3. **If nobody can answer yet**, register the question (`track-decisions`) and list its id
   under `decisions` at the place that waits for it. Give the task a range that covers the possible answers, or leave it without an estimate; it shows as waiting and the plan cannot be confirmed meanwhile.
4. **Come back and cite it.** The task names the requirement id, and its estimate is made, or made again, from what the requirement now says.
5. **Look at what else it touches.** A requirement that was added or changed for this work
   may be named elsewhere: `devdocs.py impact <REQ id>` of `find-dev-docs` lists the
   places. Tell the user; each is carried through by the skill that owns it.

## When a requirement changed

A plan rests on the requirements it names. When one of them changes or is retired after
the plan was confirmed, the places that name it may no longer be right. The `find-dev-docs` skill
lists them (`devdocs.py impact <REQ id>`, `devdocs.py stale`); they also show in the index at
session start. Carry the change through here, place by place:

1. Read the requirement's last `history` entry: what changed, and on what basis.
2. For each place that names it, decide with the user whether it has to change. Propose
   the change; do not make it silently, and do not change places the requirement does not
   touch.
3. Make the agreed changes, with a line in `history`: a changed requirement usually means a changed estimate, and that is the user's to approve, and render.
4. **A place that is still right needs no edit, but it does need the user's word.** Once the user has looked at the affected tasks again and agrees, set `confirmed_by` and `confirmed_on` in `project.json` anew; that is what takes them off the list.
   Never move a confirmation date on your own to clear the list.
5. When the change raises something nobody can answer yet, register it (`track-decisions`)
   instead of guessing.

**Whenever this document is confirmed, the first time too**, record which state of its
requirements it was confirmed against, if the `find-dev-docs` skill is available:

```bash
python3 <find-dev-docs skill dir>/scripts/devdocs.py seen plan
```

It writes `requirements_seen` into the source (each requirement named, with the number of
changes it has had). With that record, a later change is told from an earlier one exactly,
also when both happen on the same day. Without it only the dates can be compared, and a
change on the day of the confirmation is listed as one to look at.

## Ids of other documents

An id of another document is never left alone. The renderer writes the name with the id
in brackets, "Cancel an order (REQ-ORD-002)", for a requirement or a register item it
can read, in running text as well. Write only the id in the source; do not type the name
beside it, it would go stale.

## Language

Write the plan in the language of the project's other documents. Labels exist for English,
Korean and Japanese; for another language give the label texts in a `labels` object in
`project.json`, using `labels/en.json` as the list of keys.

## When the customer has its own format

Some customers want this document in their own template. Before delivering, look at
`docs/formats/` (the index `docs/INDEX.md` lists the formats and the kinds of document each
applies to; this document is the kind `plan`).

- **A writing process applies**: write and confirm the source here as always, then make the
  customer's document by following that `process.md` step by step. Where it does not cover a
  case, do not improvise the format: settle it with the `adopt-company-format` skill, which
  adds it to the process, and then continue.
- **The customer has a format and no process exists yet**: run `adopt-company-format`
  first. It establishes the process once; this skill does not work a template out itself.
- **No company format**: the document rendered here is the deliverable.

## What not to do

- Do not write dates into tasks. They come from effort, people and order.
- Do not shrink an estimate to meet a date, and do not spread the buffer into the tasks.
- Do not add tasks, phases or milestones the material and the user did not give.
- Do not confirm the plan yourself, and do not treat a provisional figure as settled.
- Do not edit `plan.html` or `plan.md`.
