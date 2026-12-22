---
name: write-business-process-html
description: Writes business processes as swimlane flows that show who does what, in what order and by what means, once the system is in place, and marks every step as unchanged, changed, new or removed compared with how the work is done today. Keeps one source file per process under docs/processes/source and renders a self-contained HTML document with swimlane diagrams and icons, plus Markdown. Changed and new steps cite the requirement ids that ask for them, so it is visible which process each requirement serves and which requirements appear in no process. Use whenever the user wants a business process, workflow, business flow, swimlane, or as-is and to-be flow written or updated, wants to see what a requirement is for in the flow of work, or wants to check requirements against how the work actually runs. Use after requirements exist. Not for writing requirements, and not for screen or system design.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Business processes

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

A requirement says what someone must be able to do. A process says **when they do it, after
what, and what happens next**. Laying the requirements out along the flow of work shows what
each one is for, and shows the holes: a step nobody asked for, a requirement that fits
nowhere, a hand-over nobody owns.

Each process is one flow: **the work as it will run once the system is in place.** How it
runs today is not drawn as a second flow. Instead every step carries a mark:

| Mark | Meaning | Needs |
|---|---|---|
| `same` | Done today, and stays as it is | Nothing; it is not being built |
| `changed` | Done today, but in a different way from now on | How it is done today, and the requirement |
| `new` | Not done today | The requirement |
| `removed` | Done today, and no longer needed | How it is done today, and the requirement |

One form covers both situations. Where nothing exists yet, every step is `new`. Where a
business or a system already runs, the marks show at a glance what the project changes.

## Nothing is drawn because it is usually so

A process is what the customer told you and what the requirements ask for. Do not complete a
flow with the steps such a business "normally" has: an approval, a notification, a
confirmation screen. Each invented step becomes work to build. When the flow has a hole, the
hole is the finding: ask, and get it into the requirements.

## Single source of truth

```text
docs/processes/
├── processes.html       generated: every process, with its diagram
├── processes.md         generated: index
├── source/              the only place to edit
│   ├── project.json
│   ├── member(MEM)/BP-MEM-001.json
│   └── order(ORD)/BP-ORD-001.json
└── md/                  generated: one Markdown file per process
```

```bash
python3 <skill-dir>/scripts/render_spec.py docs/processes             # write everything
python3 <skill-dir>/scripts/render_spec.py docs/processes --check     # validate only
python3 <skill-dir>/scripts/render_spec.py docs/processes --next-id ORD
```

`<skill-dir>` is the folder this file is in. Never edit a generated file. Area folders are
named `<folder>(<CODE>)` with the area codes of the requirements specification, and a
process id is `BP-<AREA>-<NNN>`. An id is never reused or renumbered.

## Workflow

1. Read the requirements and what is known about today's work
2. Decide which processes there are
3. Get what is missing from the user
4. Write each process
5. Render, show, and have the user confirm

## 1. Read

Get the requirements from the lookup of `find-dev-docs`, not by opening every file:
`devdocs.py requirements` prints the areas, the actors, the glossary and every requirement in
a line with its status; `devdocs.py requirements ORD` (area codes or ids) prints those in
full, without their history. Read the list whole, then take in full the areas these
processes touch; read `stakeholders.json` as it is. When the lookup is not available, read
`docs/requirements/source/`. Read the meeting notes (and discussion records of earlier versions, when there are any)
for how the work is done today. If `docs/processes/source/` exists, you are continuing, not starting:
`render_spec.py docs/processes --brief` prints every process with its steps by name, and
`--brief BP-... ...` prints those processes in full. Read the list whole and take in full
what you will change and what hands over to it; read every file only when the work is about
all of them (confirming, or a review the user asks for).

Work from **agreed** requirements. A step may rest on one that is still `unreviewed` or
`reviewing` only when the user asks for it; the renderer warns.

## 2. Decide the processes

Cut the work into small processes and connect them, rather than drawing one long flow. A
process runs **from one settled state to the next**: it ends where something is true that
was not true before, and where the work is handed to someone else or waits for something.

- "Accept an order" ends when an order waiting for payment exists, or the member knows why
  it could not be accepted.
- "Pay for an order" starts from that order and ends when it is confirmed.
- "Ship an order" starts from the confirmed order.

Cut this finely on purpose. A small process has room for what a long one skips: what happens
when the step fails, which system is used for it today, where a rejected case goes. One
purpose, one trigger, one outcome; usually four to ten steps. A flow that no longer fits on
one screen is two processes.

For each, write a `title`, the `purpose` (what is achieved), the `trigger` (what starts it)
and the `outcome` (what is true when it ends, including the unsuccessful ending). If you
cannot state the outcome in one sentence, the process is not cut right.

### Processes follow one another

Where a process ends and another takes over, say so on the step that hands over:

```json
{ "key": "confirm", "lane": "shop", "kind": "end", "name": "Confirm the order and email the member",
  "means": "new_system", "change": "new", "requirements": ["REQ-ORD-005"],
  "next": [ { "process": "BP-ORD-004" } ] }
```

A `next` entry names either a step of the same process (`to`) or another process
(`process`). When the continuation depends on the situation, give several entries with
`when`:

```json
"next": [ { "process": "BP-ORD-004", "when": "in stock" },
          { "process": "BP-ORD-007", "when": "made to order" } ]
```

Any step can hand over, not only an end step; an end step can only hand over. The receiving
process needs nothing written: the diagram of each process shows where it comes from and
where it continues, both as boxes that open the other process, and the document opens with a
**process map** of all processes and the hand-overs between them. Use it to check the
whole: a process nothing leads to should really be a starting point, and a process that
leads nowhere should really be where the work ends.

## 3. Get what is missing

Requirements rarely contain the whole flow, and almost never contain today's way of working.
For each process, list what you do not know:

- **Order and hand-overs.** What happens first, who passes what to whom.
- **Branches.** Under which condition does the flow split, and where does each branch go?
- **Returns.** When something is rejected, to which step does it go back?
- **Failure.** For every step that can fail, what happens then? Each failure is a branch that
  ends somewhere: back to an earlier step, in an unsuccessful end, or in another process. A
  flow that shows only the case where everything works is half a flow. If the requirements
  and the records do not say what happens, that is a question for the interview, not
  something to fill in. The kinds of failure to ask about are listed below.
- **Means.** Is the step done by hand, by phone, on paper, in a spreadsheet, in an existing
  system? Work outside any system is easy to miss and is often what the project replaces.
- **Today.** For every step that will change or disappear, how exactly is it done now:
  through which system, file or person, and what happens today when it goes wrong?

Ask about real cases rather than the ideal: "the last time an order was cancelled, what did
you do first?" Ask how often a step does not go as described; the answer is a branch.

Ask the way the `discuss-requirements` skill describes when it is available. Where an
answer is a new need or rule, have it reflected with `write-requirements-spec-html` first,
with the conversation as its source; the step then cites the new requirement id. This skill never edits `docs/requirements/`.

Go through the steps one at a time and ask what can go differently at each. These are the
usual kinds; ask about the ones that fit the step, not all of them every time:

- what the step relies on does not match reality (the stock on the shelf differs from the
  order, the address is wrong);
- something the step needs is not there (packing material, a form, the person in charge);
- another party does not answer or refuses (the carrier issues no waybill number, the
  payment company times out);
- the step is done late, twice, or by someone else.

You may recommend a step ("shops usually tell the member when the parcel leaves"), saying
what it is for and what it costs. The user decides. See Proposals below.

### When the answer is not known yet

The person you are talking to often cannot answer on the spot: they have to check with
their own team, another department, or an outside party. That is a normal result of an
interview, not a gap to fill. **Never guess the answer and never drop the question.**

Questions are not kept in the process file. Register the question in the decision register
with the `track-decisions` skill (one question that can be answered as it stands, who has
to answer, and `raised.doc` set to `process` with the process id and step), then list its
id at the step it belongs to:

```json
{ "key": "pick", "lane": "warehouse", "name": "Pick and pack the products",
  "means": "manual", "change": "same", "decisions": ["DEC-004"] }
```

- A question about the process as a whole (is there a process at all, where does it end)
  is listed under the process's own `decisions`.
- Draw the flow only as far as it is known. Do not add the branch the answer would create
  until the answer is there.

A step with a waiting question carries a "?" mark in the diagram, the question is shown
under the step with its id, and the Traceability tab lists the questions by who has to
answer. **A process cannot be confirmed while an item it lists is waiting.**

Carry this state for the whole interview: at the end, tell the user what is waiting and on
whom. When an answer comes back, settle the item in the register, have a new need or rule
reflected in the requirements first, and draw what it decides (a branch, a step, a
hand-over to another process); the step then cites the requirement.

## 4. Write a process

```json
{
  "id": "BP-ORD-002",
  "title": "Cancel an order",
  "purpose": "A member takes back an order before it is prepared.",
  "trigger": "A member asks to cancel an order.",
  "outcome": "The order is cancelled and refunded, or the member knows why it cannot be.",
  "status": "draft",
  "steps": [
    { "key": "ask", "lane": "member", "kind": "start",
      "name": "Ask to cancel the order",
      "means": "new_system", "change": "changed",
      "now": "Phones the shop.",
      "requirements": ["REQ-ORD-001"] },
    { "key": "time", "lane": "shop", "kind": "decision",
      "name": "Within 1 hour of payment?",
      "means": "new_system", "change": "new", "icon": "clock",
      "requirements": ["REQ-ORD-001"],
      "next": [ { "to": "cancel", "when": "yes" }, { "to": "refuse", "when": "no" } ] }
  ]
}
```

A step has:

- `key`: lowercase, unique in the process, stable.
- `lane`: who does it; a lane key from `project.json`. A system is a lane like any other.
- `name`: what is done, as a short sentence with a verb. A decision is written as a question.
- `kind`: `start`, `task` (the default), `decision` or `end`. A process has at least one
  start and one end. More than one end is normal: a flow can end well or end refused.
- `means`: how it is done: `manual`, `phone`, `email`, `paper`, `spreadsheet`,
  `existing_system`, `new_system`, `external_system`.
- `change`: `same`, `changed`, `new`, `removed`.
- `now`: for `changed` and `removed`, how the step is done today, in one sentence: who,
  with what (which file, which screen, who phones whom). A `new` step has none.
- `requirements`: for `changed`, `new` and `removed`, the requirement ids that ask for it.
- `detail`, `input`, `output`: optional; what exactly is done, what is needed, what results.
  Write `detail` only when it adds a fact the `name` lacks; never restate the name.
- `icon`: optional; see Icons.

**Flow.** A step leads to the one written after it unless it says otherwise. A step with
`next` leads only where `next` says: to hand over to another process and also go on here,
list the following step in `next` too, each entry with its `when`. Give `next`, a
list of `{ "to": "<key>", "when": "<condition>" }`, where the flow branches or jumps. A
decision needs two or more entries, each with `when`. Going back to an earlier step is
written the same way and is drawn as a dashed return line.

**Removed steps** are not part of the new flow, so nothing leads to them by default. Say
where a removed step used to sit with `"after": "<key>"`, and where it led with `next`. It
is drawn in its place, struck through, with faint lines.

**Detail.** Write steps at the level where one person or one system does one thing. "Process
the order" is too coarse to design from; "check stock", "authorize payment" and "confirm the
order" can each be built and tested.

### Lanes

`project.json` lists the lanes once, in the order they should appear from top to bottom:

```json
"lanes": [ { "key": "member", "name": "Member", "kind": "customer" },
           { "key": "shop", "name": "Shop system", "kind": "system" },
           { "key": "warehouse", "name": "Warehouse team", "kind": "team", "icon": "warehouse" } ]
```

`kind` is `person`, `team`, `organization`, `customer`, `system` or `external`. Use the
actors and stakeholders of the requirements specification, with the same names. Only lanes a
process uses are drawn in its diagram.

### Icons

Icons make a flow readable at a glance, so use them deliberately and consistently.

- Every lane has an icon, from its `kind` unless `icon` names another.
- Every step shows an icon in the diagram: the one named in `icon`, or else the icon of its
  `means`. Name an `icon` when it says what happens better than the means does: `mail` for
  "send a confirmation email", `search` for a check, `truck` for a hand-over to the carrier.
- Use the same icon for the same kind of action in every process. An icon that means
  "notify" in one flow and "wait" in another is worse than none.

The icons are the whole Lucide set (about 2,500), kept inside the skill at a fixed version.
Do not list or read `icons.json`; search it for the few names you need:

```bash
python3 <skill-dir>/scripts/render_spec.py --icons approve
python3 <skill-dir>/scripts/render_spec.py --icons invoice
```

It prints the icons whose name or tags hold every word, best match first. Search in
English, one word at a time; try a more general word when nothing fits. The renderer
refuses a name that is not in the set, and a rendered document holds only the icons it
uses.

Common ones, to keep processes alike: `user`, `users`, `building-2`, `headset`, `store`,
`warehouse`, `truck`, `monitor`, `server`, `database`, `globe`, `smartphone`, `bot`, `cog`,
`hand`, `phone`, `mail`, `message-square`, `bell`, `send`, `file-text`, `sheet`, `printer`,
`clipboard-list`, `receipt-text`, `pencil`, `search`, `circle-check`, `calculator`, `clock`,
`shopping-cart`, `package`, `scan-barcode`, `credit-card`, `banknote`, `play`, `flag`.
Prefer one of these when it fits, and look for another only when none says what the step
does.

Never write SVG yourself and never take an icon from a website or a file the user did not
give for that purpose. When nothing in the set fits, leave `icon` out; the step then shows
the icon of its means.

### Proposals

When it helps the user to see a recommended step in the flow before deciding, register a
proposal with the `track-decisions` skill (what you recommend, in plain words, and why; who
approves) and put the step into the flow with the item's id:

```json
{ "key": "list", "lane": "warehouse", "name": "Open the picking list on screen",
  "means": "new_system", "change": "new", "decisions": ["DEC-009"] }
```

A step that lists a waiting proposal is drawn with a dotted outline and listed on the
Traceability tab, and **a process cannot be confirmed while it has one**. It ends in one of
two ways: the proposal is approved, becomes a requirement, and the step cites that
requirement; or it is rejected and the step is removed.

## 5. Render and confirm

Render and deal with every message. An error stops the render. Warnings name what to look
at: a step that cannot be reached, a step resting on a requirement that is not agreed, a
proposal waiting, questions waiting for confirmation and on whom, and agreed requirements
about what users do that appear in no process.

The last kind is the point of the exercise. For each, either add the step where it belongs,
or, when it truly belongs to no flow, list it in `project.json` under `no_process` with the
reason.

Show the user each process and ask whether the flow is right: the order, the branches, who
does what. A process is `draft` until the user confirms it; then set `status` to
`confirmed` with `confirmed_by` and `confirmed_on`. Do not confirm one yourself. When a
confirmed process changes, set it back to `draft`.

Report where the files are, which processes are confirmed, what you asked and what was
decided, and which warnings remain.

## project.json

- `title`, `summary`, `lang`.
- `decisions_root`: normally `docs/decisions`, the decision register. Proposals and
  questions are read from there.
- `requirements_root`: normally `docs/requirements`. With it the document shows requirement
  titles and finds the requirements that appear in no process.
- `areas`: `code`, `folder`, `name`.
- `lanes`: see Lanes.
- `no_process`: requirements that belong to no flow, each with `id` and `reason`.
- `history`: one entry per change: `date`, `summary`, `source` (`kind`, `label`, `ref`),
  `by`. The source is what the change was based on: a requirement, meeting notes, the
  conversation with the user.

## The document

`processes.html` opens with the process map, then lists the processes, searchable by process
and step name and narrowed by area, and shows one process below: its purpose, trigger and
outcome, the swimlane diagram, and a table of the steps with who, means, change, how it is
done today,
what follows, and the requirements. Boxes at the edges of a diagram name the process it comes
from and the processes it continues in. Colours mark the change of each step. Pointing at a step
highlights the lines through it; clicking it jumps to its row. The Traceability tab lists
where each requirement appears and which appear nowhere. Printing shows every process.

## When the requirements do not say enough

Drawing a flow step by step shows what the requirements leave out: what happens when a step fails, who decides at a branch, what is done today. That is normal: some gaps only show when the work is done in earnest. Going back
is part of the work, not a failure of it, and it follows one path so that nothing is
decided in the wrong place:

1. **Stop on that point.** Do not settle it here as a matter of how the flow is drawn; what must be
   true whichever way it is done here is a requirement. Go on with the parts that do not
   depend on it.
2. **Have it settled as a requirement.** A requirements conversation with
   `discuss-requirements`, saying which place raised it (`BP-ORD-002`, step `pick`), then reflected with
   `write-requirements-spec-html`. This skill never edits `docs/requirements/`.
3. **If nobody can answer yet**, register the question (`track-decisions`) and list its id
   under `decisions` at the place that waits for it. The step carries the question mark until it is answered.
4. **Come back and cite it.** The step or branch names the requirement id, and only then is it drawn as agreed.
5. **Look at what else it touches.** A requirement that was added or changed for this work
   may be named elsewhere: `devdocs.py impact <REQ id>` of `find-dev-docs` lists the
   places. Tell the user; each is carried through by the skill that owns it.

## When a requirement changed

A process rests on the requirements it names. When one of them changes or is retired after
the process was confirmed, the places that name it may no longer be right. The `find-dev-docs` skill
lists them (`devdocs.py impact <REQ id>`, `devdocs.py stale`); they also show in the index at
session start. Carry the change through here, place by place.

Follow `references/situations.md`, "When a requirement changed": read what changed, go
through the places with the user, change what is agreed, and confirm again only on the
user's word. Never move a confirmation date on your own to clear the list.

**Whenever this document is confirmed, the first time too**, record which state of its
requirements it was confirmed against, if the `find-dev-docs` skill is available:

```bash
python3 <find-dev-docs skill dir>/scripts/devdocs.py seen process BP-ORD-002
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

Write in the language of the requirements and set `lang`. Labels exist for `en`, `ko` and
`ja`; for another language give every label in a `labels` object in `project.json`, using
`labels/en.json` as the list of keys. Keys and ids stay in ASCII.

## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats; this document is the kind `process`).
When a format applies or the customer has one, follow `references/situations.md`, "When
the customer has its own format". With no company format, the document rendered here is
the deliverable.

## What not to do

- Do not draw a second, separate flow for today's process. Mark the steps.
- Do not draw one long flow where several processes follow one another. Cut and connect.
- Do not leave out what happens when a step fails.
- Do not add a step no one asked for, and do not cite a requirement that does not ask for
  the step in order to pass the check.
- Do not describe screens, buttons or tables. A step says what is done, not how the system
  is built.
- Do not edit `docs/requirements/` or any generated file.
- Do not answer an open question yourself, and do not leave it out because nobody could
  answer it today.
- Do not keep a proposal or a question inside a process file; register it and list its id.
- Do not mark a process confirmed without the user's confirmation.
