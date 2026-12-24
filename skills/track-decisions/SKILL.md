---
name: track-decisions
description: Keeps one register of everything in the project that waits for someone's decision or answer, proposals and open questions alike, under one numbering (DEC-001), with who has to answer, what was decided, by whom, where that is recorded and which requirement now carries it. One source file per item under docs/decisions/source, rendered to HTML and Markdown that list what is waiting by the person to ask. Use whenever a proposal needs the user's or the customer's approval, a question comes up that nobody present can answer, an answer or a decision arrives for a registered item, the user wants to see what waits, or the user wants to answer the waiting items on the decisions page itself or says they have answered there and the answers should be applied. The requirements, process, database and architecture skills refer to items here instead of keeping their own. Not for writing the requirement that results.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Decisions needed

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

During requirements and design, two kinds of thing keep coming up that the work cannot
settle by itself:

- a **proposal**: you recommend something nobody asked for, and someone has to approve it;
- a **question**: something only someone else knows or can decide.

Both wait for a person, both end in a decision, and both then change the documents. They
are kept in one place, `docs/decisions/source/`, one file per item, numbered `DEC-001`,
`DEC-002`, ... across the whole project. The other documents point to the item by its id
and hold nothing else about it.

```
proposal or question (DEC-012, waiting)
   → the person asked decides or answers       (outcome recorded here, with where it was said)
   → the requirement is written or changed     (write-requirements-spec-html; the id is listed here)
   → the designs follow the requirement        (process, database, architecture cite the REQ id)
```

A rejected proposal stays in the register, so that it is not proposed again and the reason
can be found.

## When to add an item

- You are about to put something into a design that no requirement asks for. Add a
  proposal, and mark the thing in the design with the item's id.
- The user cannot answer something on the spot and has to check with someone. Add a
  question.
- A technology the customer named raises a concern when you look at it. Add a proposal
  for the alternative.
- A choice has real alternatives and someone must pick (where it runs, how users sign in).
  Add a proposal with the options compared.
- You are about to tell the user that something is open, undecided, to be settled later,
  or waiting for someone, in whatever words. Add the item first, in the same turn, and say
  its id when you say it ("still open: DEC-031, which shelf label is printed"). What is
  called open in the conversation and is not in the register is forgotten when the session
  ends, and the user finds nothing where they were told to look. The same holds for a
  summary at the end of a piece of work: every point under "open" or "to decide" carries
  the id of its item.

Do not add an item for what the user can answer right now: ask, and record the answer in
the discussion. Do not add one for something already decided: that is a requirement.

An item is one question that the project has to settle and that only a person can settle.
What follows from that:

- **One matter to an item.** Never a list of values with "approve these". A dozen values
  in one item cannot be answered: most of them you can set from the requirements, and the
  few that needed a person are lost among the rest. Set what the requirements settle
  and what the design can set (next point), write it into the design, and add one item
  for each matter that still needs a person.
- **Not a value the design can set.** That no requirement states a value does not make it
  a matter for a person. Rows on a page, the format a date is shown in, the default order
  of a list, how long a request waits before it is given up: whichever value is chosen,
  what the customer gets is the same, and changing it later costs one line. The designer
  sets such a value and writes it into the design. An item is for a value whose answer
  changes what the customer gets, the cost, the schedule or the work of another team. The
  test: "if this value turns out wrong, is it put right by changing one line of the
  design?" If yes, it is not an item. The same holds when the user says they want values
  approved: say which ones went into the design, and add an item only for one that passes
  the test.
- **Not what a requirement already answers.** That is designed, not asked.
- **Not what differs from person to person or from computer to computer.** Which name
  someone signs with, which account, a setting of their own tool: each person sets it for
  themselves. Asked as an item it gets one answer, and everyone else then works with the
  answer of one person.
- **No name of a person and nothing personal in an item**, beyond who has to answer and
  who decided. Write the role ("each developer") where a text needs someone.
Before adding, look for an existing item on the same matter (`--waiting`, or the
`find-dev-docs` skill) and extend it instead of opening a second one.

## Writing an item

On first use in a project create `docs/decisions/source/project.json` (described in
`references/items.md`); `--next-id` needs it. Get the id with `--next-id`. A new item goes
in `docs/decisions/source/waiting/<id>.json`.

```
docs/decisions/
├── decisions.html, decisions.md      generated
└── source/                           the only place to edit
    ├── project.json
    ├── waiting/                      what waits for someone now
    │   └── DEC-004.json
    └── settled/
        └── 2026-12/                  closed in that month: approved, answered, rejected, withdrawn
            └── DEC-001.json
```

The folder follows the status. After settling or withdrawing an item, run the renderer with
`--tidy`; it moves the file. Everything refers to an item by its id, never by its path, so
moving it breaks nothing.

**Before you write or change an item, read `references/items.md`**: every field of a question and of a proposal with an
example of each (who it waits on, the options and what each leads to, what was checked, where the answer is
reflected), and `project.json`. Do not write an item from memory of another one.

## When an answer comes

Only the person asked can settle an item. Never fill in an outcome from what seems likely.

```json
"status": "approved",
"outcome": { "decided": "Go with Fargate. We do not want to look after servers.",
             "option": "Amazon ECS on Fargate",
             "by": "Park (customer, project owner)", "on": "2026-12-02",
             "source": { "kind": "meeting", "label": "Weekly meeting, 2026-12-02", "ref": "docs/meetings/2026-12-02-weekly.md" } },
"reflected_in": ["REQ-COM-008"]
```

1. Set `status`: a proposal becomes `approved` or `rejected`; a question becomes `answered`.
2. Write `outcome`: `decided` in their words as far as possible, `by`, `on`, and the
   `source` where it was said (`kind` is `meeting`, `document`, `issue`, `email`, `chat`,
   `web`, `interview` or `verbal`; give `ref` when there is a file or link; for something in
   one of the team's tools, in the form the working rules give for that tool:
   `python3 <skill-dir>/../define-working-rules/scripts/rules.py cite <tool>`). For a proposal with
   options, `option` names the one chosen, which need not be the one recommended.
3. Remove `waiting_on`.
4. Have the result written into the requirements with `write-requirements-spec-html`: a new
   requirement, or a change to one, whose history cites this item. List the ids in
   `reflected_in`. When no requirement is needed (the answer only confirmed what is already
   written, or the proposal was rejected), say why in `no_requirement`.
   The renderer checks the claim: each requirement listed must exist and name
   this item (normally in the history entry that made the change, as `DEC-012`). So write
   the requirement first and list it here afterwards.
   An item raised in the rules (`raised.doc` is `rules`) is carried to the rules instead:
   each rule it covers gets `agreed` with who answered and when, or is taken out or
   rewritten as decided, and `no_requirement` says that it is a rule of the team.
5. Update the designs that pointed to the item: they now cite the requirement, and the
   proposed mark or the question comes off.

### Answers given on the page

The user can answer waiting items on the decisions page itself instead of in the chat. When they want to, or say
they have ("I answered the decisions on the page, apply them"), read `references/answers-on-page.md`: how the page
is served, how the answers are read, recorded in the register and reflected in the documents, and removed when
applied. An answer on the page changes nothing in the register until you apply it.

### When a decision is overturned later

What was decided once and is decided differently now must not go on being cited as if it applied. Read
`references/overturned.md` before you change anything: the old item is not edited, a new one supersedes it.

### A number that should not have been an item

An item that was never a question for the project (a bundle to approve, a matter of one person, something a
requirement already settled) is not withdrawn and not deleted: it is made void, only on the user's word. Read
`references/void.md` first: the command, the three texts that are written anew, and what follows for the documents
that cite it.

## How the other documents use an item

The requirement, the process step, the entity, the component and so on carry only the id.
The text of the proposal or the question lives here, once.

- While the item is `waiting`, the thing it marks is shown as proposed or as having a
  question, and its document cannot be confirmed.
- When the item is settled and reflected, the mark comes off and the thing cites the
  requirement.

What the user decides in conversation with you settles the item at once: `outcome.source`
is `{ "kind": "interview", "label": "Conversation with <their name>, <the day>" }`. What a
meeting between people decided has the meeting notes as its source
(`{ "kind": "meeting", "label": ..., "ref": "docs/meetings/<date>-<words>.md" }`). A
conversation with you leaves no record of its own to point to, and needs none: the item
holds what was decided, by whom, when and why.

## Render and report

```bash
python3 <skill-dir>/scripts/render_spec.py docs/decisions
python3 <skill-dir>/scripts/render_spec.py docs/decisions --tidy       # after a status changed: move the files, then render
python3 <skill-dir>/scripts/render_spec.py docs/decisions --waiting    # a quick list
python3 <skill-dir>/scripts/render_spec.py docs/decisions --check      # validate only, write nothing
```

It writes `decisions.html` (what is waiting, by who has to answer; every item with search;
what was settled) and `decisions.md`. Every list has the item raised last first, so what
was just asked is at the top; the page has a control for the other orders (oldest first,
and under Waiting the day an answer is needed by). An error stops it. A warning names a settled item
that no requirement carries yet.

At the end of any session that added or settled items, tell the user what is waiting and
on whom, grouped by person, so that they can go and ask. That list is the point of the
register.

## What not to do

- Do not settle an item yourself, and do not record an outcome nobody stated.
- Do not keep a proposal or a question only inside another document. That holds for the
  rules of the team too: rules proposed and not answered are one proposal for each topic
  here (the rules with their ids in `context`, "agree to all" as the recommended option
  when you would), not a state that only the rules document shows.
- Do not open a second item for a matter that already has one.
- Do not delete an item or reuse an id.
- Do not write a summary of a meeting here; record the meeting where meetings are
  recorded and point to it.
- Do not edit `decisions.html` or `decisions.md`.
