---
name: write-requirements-spec-html
description: Writes and keeps up to date a requirements specification under docs/requirements/, from meeting notes, customer documents, issues, emails, and records of discussions. Each requirement states who must do what, has a stable id (REQ-MEM-001), a category, priority, status, acceptance criteria, and a change history that records what each change was based on. The output is a searchable HTML page plus one Markdown file per requirement. Use whenever the user asks to write, organize, or update requirements, a requirements definition, or a requirements specification in any language, or brings new material such as meeting notes and asks to reflect it in the requirements. Not for design documents (table design, API design, screen item definitions) and not for test specifications.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Requirements specification (HTML)

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

`<skill-dir>` in the commands below is the folder of this skill, the one this file is in.

This skill maintains one requirements specification per project. It is a living document:
written once, then updated every time a meeting, a customer document, or a decision changes
what is required. The deliverable is a searchable HTML page for reading and finding, and one
Markdown file per requirement for the repository.

Three ideas run through everything below.

**The specification is the single source of truth.** A requirement is stated in exactly one
place: its own file under `source/`. Meeting notes, emails, and issues are evidence for a
requirement, not the requirement. The HTML and Markdown are generated from the source and
never edited. Other documents (issues, design, test specifications) refer to a requirement by
its id instead of copying its text, because a copy goes stale the day the original changes.

**A requirement says who must do what.** Its subject is an actor and its verb an obligation:
"Member must be able to cancel their own order within 1 hour after payment." A sentence with
no actor ("orders can be cancelled") or no testable action ("cancellation should be easy") is
not yet a requirement.

**Requirements are not design.** A requirement comes from the people who will use or own the
system and says what must be true. How it will be built (tables and columns, API paths and
payloads, the items on a screen) is stated as fact in a design document. When source material
contains design, do not turn it into a requirement. If it would help whoever writes the
design later, keep it as a design note on the requirement it concerns, worded as the idea it
was ("idea to record the time in a `withdrawn_at` column"), not as a decision.

## Workflow

The same steps apply to the first version and to every update. On the first run there is no
existing specification, so step 4 only merges duplicates within the new material.

| Step | What is done | Done when | Read first |
|---|---|---|---|
| 1. Read | The existing specification and the new material | Every requirement of the areas the material touches was read | below |
| 2. Extract | Candidate requirements out of the material | Every statement of a need, a number, a decision and an open point is noted | below |
| 3. Place | Area, topic, actor and category of each candidate | Each has one area and one actor from the lists, or a question about it | `references/placing.md` |
| 4. Reconcile | Each candidate against what exists | Each is the same as, changes, cancels, conflicts with an existing requirement, or is new | `references/reconciling.md` |
| 5. Interview | What is missing, asked one question at a time | Nothing is filled with an assumption: it is answered, or registered as a question | below, `references/questions.md`, `references/nonfunctional.md` |
| 6. Write the source | The files under `source/` | Every change has a history entry with its source | `references/source.md` |
| 7. Render and report | The page, the Markdown, and what to tell the user | The render passes and the user was told | below |

**The detail of a step is in the file named for it. Read that file when you reach the step,
every time**: also when you come back to the step later in a long session, and when the
conversation was summarized and the file is no longer in front of you. Do not work a step
from what you remember of its file. What is written in this file holds through every step.

## 1. Read

Look for `docs/requirements/source/`. If it exists, read `project.json`, `areas.json`,
`actors.json`, `stakeholders.json`, `glossary.json`, and the requirement files of every area
the new material touches. You cannot reconcile against requirements you have not read.

Then read all of the material the user pointed to: meeting notes, customer documents, issues,
emails, web pages. For each piece note what kind it is, its date, and where it can be found
(path, URL, issue number). That becomes the "based on" of every change it causes.

Use another base folder than `docs/requirements/` only when the user names one or the project
already keeps its requirements elsewhere.

## 2. Extract

Go through the material and pull out every statement about what the system or its users must,
should, or must not do. Keep the wording close to the material for now. Also collect:

- decisions that change or cancel something required earlier,
- numbers and limits (deadlines, counts, response times),
- questions the material raises but does not answer,
- design ideas, to be kept as notes on the requirement they concern, if worth keeping.

A wish, a complaint, or a description of today's process is often a requirement in disguise.
Extract the need behind it, and confirm that reading in step 5 if it is not obvious.

**A wish of the person who decides is a requirement that is agreed.** Requirements are
seldom given as orders: "I'd like it to...", "it would be good if...", "it should..." is how
they are said. When the user who decides the matter says one, write it as a requirement with
status `agreed`; do not leave it `unreviewed` or `reviewing`, and do not ask them to confirm
that they meant it. What they left open in it (a number, a case they did not speak to) is a
question in the decision register, and while a question waits on a requirement its status is
`reviewing`: write in the history that they want it, and set `agreed` when the last question
on it is answered. The renderer refuses an agreed requirement with a question waiting on it.

## 3. Place each requirement

Read `references/placing.md`: how the area is chosen (it is part of the id and never changes), when a topic or an
actor is added, and the six categories. An actor the material does not name is asked, not guessed.

## 4. Reconcile

Read `references/reconciling.md`: the five cases a candidate falls into, what to do with a need the material leaves
half decided, and which status fits which situation. One requirement holds one need; a conflict the material
does not settle is never settled by you.

## 5. Interview

Fill the gaps by asking the user, one question at a time and never as a long list, with
the context beside each question and, where the answer is a choice, named answers to pick
from (the tool's question dialog when it has one). Ask about:

- a requirement whose actor, action, or area is unclear,
- conflicts found in step 4,
- how a requirement will be judged satisfied, when no acceptance criterion can be derived,
- the non-functional checklist (`references/nonfunctional.md`).

Never fill a gap with an assumption. What the user cannot answer yet is recorded as an open
question (`references/questions.md`, "Where open questions are kept"). A requirement with a question waiting on it has the status
`reviewing`, also when the people who decide said they want it; one nobody has looked at yet, with nothing asked, is `unreviewed`.

Four things look like help and are the same filling of a gap:

- **A requirement the material implies.** "Released when nobody shows up" needs a way to
  know that somebody showed up; replacing a spreadsheet suggests a view of what is free.
  Neither is in the material. Do not write them as requirements, however sure they seem:
  register a question or a proposal that says what the stated requirement needs in order
  to work, linked to that requirement. The requirement is written when the item is settled.
- **An acceptance criterion that decides something.** A criterion restates the requirement
  as something checkable. One that settles a boundary or a tie the material leaves open
  (whether two bookings that only touch overlap, which of two simultaneous requests wins)
  is a decision. Register the question, and either leave the criterion out or write it as
  proposed (`references/questions.md`, "Where a statement comes from"): it is then shown as a proposal and never
  as something the customer said. The same holds for a clause of the `statement` itself.
- **A quality marked as not applying.** `not_applicable` is somebody's statement, recorded
  with who said it and when. When a quality looks irrelevant, say so and ask; until then
  leave it out, and it shows as unconfirmed.
- **A file that stands in for the source.** Cite the material as it was given (its kind,
  a label, who sent it and when). Do not type its content into a new file under
  `docs/inbox/` or elsewhere and cite that: a copy you wrote is not the customer's email.
  Ask the user to put the original in the repository when a link is wanted.

Read `references/questions.md` before you register, move or settle a question, and before you write a criterion or
a quality the material does not give: it says where the origin of each statement is recorded, where questions are
kept, who a question goes to and how it is worded, and what to record while it is open.

## 6. Write the source

Read `references/source.md` before you write or change a file: the folder tree, how an id is given out
(`--next-id`), every field of a requirement file with an example, how a source is written, the project files, and
the language. Do not write a field from memory. Only the files under `source/` are edited.

## 7. Render and report

```bash
python3 <skill-dir>/scripts/render_spec.py docs/requirements
```

The script checks the whole source (every requirement has a defined actor that appears in its
statement, sits in the folder of its area, has a history with a source, is not a duplicate of
another, and so on), then writes `requirements.html`, `requirements.md`, and `md/`. Errors
stop it and say what to fix. Use `--check` to validate without writing and `--no-md` when the
user wants only the HTML.

Then tell the user, briefly:

- what was added, changed, and retired, by id,
- the conflicts and open questions, grouped by who each is waiting on, so the user can take
  them to the right people,
- which requirements are still undecided (`unreviewed`, `reviewing`),
- which non-functional qualities are still unconfirmed.

When the material came from design or planning work that found a gap (the discussion
record says which place raised it), say that the requirement is in and that the work can go
on from it, naming the id to cite there.

When an existing requirement was changed or retired, also say what the change touches. If
the `find-dev-docs` skill is available, run its `devdocs.py impact <id>` for each such
requirement and pass on which confirmed documents name it and now have to be looked at
again, which documents in progress name it, and which waiting register items concern it.
Do not change those documents from this skill.

## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats; this document is the kind `requirements`).
When a format applies or the customer has one, follow `references/situations.md`, "When
the customer has its own format". With no company format, the document rendered here is
the deliverable.

## What not to do

- Do not edit `requirements.html`, `requirements.md`, or anything under `md/`. They are
  overwritten on every render.
- Do not delete a requirement file. Retire it.
- Do not write an open question into a requirement. Register it and list its id.
- Do not copy a requirement into another area because it is relevant there. Link it with
  `related`.
- Do not write a requirement without a source. If it came from the user in this conversation,
  the source is an interview with today's date.
