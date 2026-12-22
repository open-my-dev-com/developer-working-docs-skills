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

1. Read the existing specification and the new material
2. Extract candidate requirements
3. Place each one: area, topic, actor, category
4. Reconcile with what already exists
5. Interview for what is missing
6. Write the source files
7. Render and report

The same steps apply to the first version and to every update. On the first run there is no
existing specification, so step 4 only merges duplicates within the new material.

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
that they meant it. What stays open is only what they left open in it (a number, a case
they did not speak to): that part is a question, the rest is agreed.

## 3. Place each requirement

### Area

An area is what the requirement is about: member, order, payment. It is a property of the
requirement itself and does not change, which is why the area code is part of the id. Decide
it by the thing the requirement concerns, not by where it happens: changing a member's
address from the order screen is still about the member's information.

Areas are defined in `areas.json`. Work with the existing list. Propose a new area only when
a requirement is about something no existing area covers, and confirm it with the user before
adding it. One area, by convention `common`, holds requirements on the system as a whole that
belong to no single subject, such as overall performance or security rules.

### Topic

When an area grows, its requirements fall into natural groups (sign-up, profile). A topic is
such a group: a subfolder inside the area, listed under the area in `areas.json`. Introduce a
topic when it makes an area easier to find things in, and feel free to regroup later. Topics
are only a way of filing: a requirement's id does not contain its topic, so moving a file to
another topic changes nothing else.

### Actor

Every requirement names the actor who acts: a kind of user, another system, or "the system"
itself for behaviour nobody triggers. Actors are defined once in `actors.json`, and a
requirement uses exactly one of those names. Before adding an actor, check whether an existing
one means the same thing under another word (member, customer, user); two names for one actor
is how requirements start to contradict each other. If the material does not say who acts,
do not guess: ask.

### Category

| `category` | What it states |
|---|---|
| `business` | A goal or rule of the business that the system serves |
| `functional` | Something an actor must be able to do, or the system must do |
| `nonfunctional` | How well the system must do it; needs a `quality` (see step 5) |
| `interface` | What must be exchanged with another system or organization |
| `domain` | A rule or definition of the subject matter that holds regardless of the system |
| `constraint` | A limit on the solution imposed from outside: law, budget, platform, deadline |

Unlike the area, the category can change as understanding improves, so it is a field and not
part of the id.

## 4. Reconcile

For each candidate, search the existing requirements of its area, and the common area, for
the same need. Then exactly one of these applies:

- **Same as an existing requirement.** Do not write it twice. If the new material adds
  nothing, leave the requirement alone. If it adds a reason, an acceptance criterion, or
  confirmation, update that field and add a history entry.
- **Changes an existing requirement.** Edit the statement, and add a history entry that says
  what it was before, what it is now, and why.
- **Cancels an existing requirement.** Set `status` to `retired` and add a history entry. Keep
  the file: its id is never reused and the record of why it went away stays.
- **Conflicts with an existing requirement** and the material does not say which wins. Do not
  pick one. Record the conflict on both (`related` with relation `conflicts`), and ask the
  user; if they cannot say, register a question in the decision register and list its id on
  both.
- **New.** Write a new requirement.

Within the new material itself, merge statements that express the same need into one
requirement and keep every source in its history.

One requirement holds one need. If a candidate contains "and" joining two things that could
be accepted or rejected separately, split it.

### When the material is undecided

Material often settles one part of a need and leaves another open: "the login id is the email
address, that is certain; whether a phone number should also work, we have to discuss
internally, and we may add it if it turns out to be needed." Record both halves, separately:

- The settled part becomes a requirement with the status the material supports.
- The undecided part becomes **its own requirement**, written as it would read if accepted,
  with status `reviewing`, and a question in the decision register that says what has to be
  decided and who the answer is waiting on (see "Where open questions are kept"). Link the
  two requirements with `related`.

Do not leave the undecided part out until it is decided: the next reader of the meeting notes
would have to rediscover it, and nobody would be reminded that an answer is owed. Do not fold
it into the settled requirement as "and possibly a phone number" either, because then that
requirement can no longer be agreed or tested.

When the answer arrives, the requirement moves on with a history entry based on the new
material: to `agreed` if wanted, to `retired` if not. Either way its questions are settled
in the register, since nothing is left to ask.

Choose the status by what is actually happening:

| Situation | `status` |
|---|---|
| Found in the material, nobody has discussed it yet | `unreviewed` |
| Someone has to decide or answer, and it is in progress | `reviewing` |
| Decided to set it aside for now, with no one working on it | `on_hold` |
| Asked for or accepted by the people who decide, in whatever words | `agreed` |
| Decided against, or replaced | `retired` |

## 5. Interview

Fill the gaps by asking the user, one question at a time and never as a long list, with
the context beside each question and, where the answer is a choice, named answers to pick
from (the tool's question dialog when it has one). Ask about:

- a requirement whose actor, action, or area is unclear,
- conflicts found in step 4,
- how a requirement will be judged satisfied, when no acceptance criterion can be derived,
- the non-functional checklist below.

Never fill a gap with an assumption. What the user cannot answer yet is recorded as an open
question (see below). A requirement with a question waiting on it has the status
`reviewing`; one nobody has looked at yet, with nothing asked, is `unreviewed`.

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
  proposed (see "Where a statement comes from"): it is then shown as a proposal and never
  as something the customer said. The same holds for a clause of the `statement` itself.
- **A quality marked as not applying.** `not_applicable` is somebody's statement, recorded
  with who said it and when. When a quality looks irrelevant, say so and ask; until then
  leave it out, and it shows as unconfirmed.
- **A file that stands in for the source.** Cite the material as it was given (its kind,
  a label, who sent it and when). Do not type its content into a new file under
  `docs/inbox/` or elsewhere and cite that: a copy you wrote is not the customer's email.
  Ask the user to put the original in the repository when a link is wanted.

### Where a statement comes from

Everything the document states is either from the material or marked as not yet settled.
The places where that is recorded, and what the renderer does about each:

| What | Where its origin is recorded | When it is missing |
|---|---|---|
| A requirement | `history[].source`: the material and who entered it | error |
| An acceptance criterion from the requirement's material | a plain sentence in `acceptance` | (nothing to record) |
| An acceptance criterion the material does not give | `{ "text": "...", "proposed": true, "decision": "DEC-005" }`: the register item that asks whether it holds | error; shown with a "Proposed" mark; an agreed requirement cannot hold one |
| A quality that does not apply | `not_applicable[]`: `quality`, `reason`, `by`, `on` | error |
| That something is being decided | status `reviewing` together with a waiting item under `decisions` | `unreviewed` with a waiting item is an error; `reviewing` without one is a warning |

When the item behind a proposed criterion is settled, write the criterion as it was decided,
as a plain sentence, add a history entry citing the item, and remove the mark; the renderer
refuses a proposed criterion whose item is settled.

### Where open questions are kept

An open question is not written into the requirement. It is an item of the decision
register (`docs/decisions/`, the `track-decisions` skill), where the questions and proposals
of every document are kept under one numbering. When the project has no register yet,
create it with `track-decisions` first; without that skill, ask the user the question
directly and leave `decisions` out. Register the question there, with
`raised.doc` set to `requirements` and `where` the requirement id, and list its id on the
requirement:

```json
"decisions": ["DEC-004"]
```

The page then shows the question on the requirement, lists open questions by who they wait
on, and filters by it, reading the register. When the item is settled, record the result
in the requirement (its statement, acceptance or status, and a `history` entry whose source
cites the item), and list the requirement id in the item's `reflected_in`. Keep the id
under `decisions`, so the reader can find what was asked and answered.

The same holds for something you recommend that nobody asked for: register a proposal and,
when it is approved, write the requirement with the item as its source. A requirement is
never created from an unapproved proposal.

What follows says how to choose who is asked and how to word the question; it applies to
the item you register.

### Who a question goes to

The person you are talking to is often not the one who can answer. A question about what the
business needs has to go to the customer; a question about what the current system can do has
to go to whoever runs it. Sending a question to the wrong side gets a guess back, so every
open question names who it is waiting on, and that name comes from `stakeholders.json`.

Each entry there is a person or group and the kind of question they answer. Typical ones:

| Who | Ask them about |
|---|---|
| The customer, speaking for the end users | What is needed, how important it is, how they will judge it done |
| A specific customer department | Rules of their own work: legal, accounting, warehouse |
| The owner of the existing system | What the system and infrastructure can do, technical limits, cost |
| The development team | Feasibility and effort of what is asked |

Decide who a question goes to by what it asks, not by who raised it: "is phone login needed?"
is for the customer, "can our SMS service send login codes?" is for the system owner, and one
undecided requirement can carry both. Build the list with the user at the start (who decides
what on this project?), and when a question fits nobody on it, ask the user who should answer
before adding a name. If the user can answer on the spot, take the answer and record it; an
open question is only for what has to wait.

An open question is written **as a question**, one that the party can answer as it stands.
It carries its own detail: name what exactly is being asked, concretely enough that the
reader sees why this party is the one asked without being told. "Can we keep order records?"
does not show that; "If withdrawn members' orders are kept for 5 years, how will storage
capacity and data separation be handled?" plainly belongs to the system owner. Do not write a
statement or a state in its place: "they are checking internally" is not a question, it is
where things stand, and it goes into `progress` (see below), dated, with who said it. Do not
add a separate note explaining the question or justifying who is asked; if the question
needs one, rewrite the question. It must be answerable without this conversation: say what
has to be decided, between which options if there are options, and what depends on it.

When one thing needs answers from two parties, first check whether it is really two
questions. Usually it is: split it, one question per party, so that each can be closed when
its answer comes. Put several parties on one question only when the same question needs every
one of them to answer or agree, for example a retention period that legal must set and the
system owner must confirm is possible.

### While a question is open

The register item has its own short log, `progress`, for what happens before it is settled:
each entry has a `date` and a `note`. Requirement `history` is for changes to the
requirement; `progress` is for the question, so nothing has to change in the requirement
for a partial answer to be recorded.

- **One party answered, another still has to.** Add a progress entry with what they said, and
  remove their name from `waiting_on`. The question stays open under whoever is left.
- **The answer shows someone else also has to answer.** Add a progress entry, and add that
  name to `waiting_on`.
- **The party asked cannot answer, or says it is someone else's call.** Add a progress entry
  saying so, and replace the name in `waiting_on`, rewording the question if it was written
  for the old party. The entry is the record of why the question moved.
- **The answer is unclear or only partial.** Record what was said as a progress entry and
  leave `waiting_on` as it is. Do not treat a vague answer as a decision.

A question is closed only when nobody is left in `waiting_on` and the answer is clear. Then
settle the item in the register with its outcome, and write the result into the requirement
with a `history` entry whose `change` states what was decided and names the item, and whose
`source` is the material the answer came in. The register item keeps the question, the
answer and who gave it; the requirement's history says what changed because of it.

### Non-functional checklist

Non-functional requirements are the ones people forget to state. Go through this list on the
first version, and again whenever the scope changes. For each quality the project has either
at least one requirement, or a recorded reason why it does not apply, or it stays visibly
unconfirmed.

| `quality` | Ask about |
|---|---|
| `performance` | How fast it must respond or run (response time, frame rate, start-up, the length of a job), how much it must handle (throughput, data volumes, peak load), and what it may use (memory, storage, battery, network) |
| `compatibility` | What it must work with and on: other systems, devices, operating systems, browsers, and their versions |
| `interaction` | Who the users are, accessibility, languages, learnability |
| `reliability` | Operating hours, acceptable downtime, recovery after failure, backups |
| `security` | Authentication, authorization, personal data, audit, legal obligations |
| `maintainability` | Who maintains it, how changes are released, logging for diagnosis |
| `flexibility` | Expected growth, installation targets, replaceability of parts |
| `safety` | Whether any function can cause harm to people, property, or the environment |
| `operations` | Monitoring, support hours, operating procedures, reporting |
| `migration` | Data and users to move from an existing system, cutover, parallel running |
| `environment` | Where it runs (servers, the users' own devices, a store or channel it is handed out through), and what the customer already mandates |

The first eight are the product quality characteristics of ISO/IEC 25010:2023 other than
functional suitability; the last three come from the IPA non-functional requirements grades.
Ask only what fits the project, in the user's terms, and also ask whether there is anything
of this kind that the list did not cover.

## 6. Write the source

```text
docs/requirements/
├── requirements.html                generated: the whole specification, searchable
├── requirements.md                  generated: index
├── source/                          the only place to edit
│   ├── project.json                 purpose, scope, history of reflected material
│   ├── areas.json                   areas and their topics
│   ├── actors.json                  who can be the subject of a requirement
│   ├── stakeholders.json            who answers which kind of question
│   ├── glossary.json                terms of the subject matter
│   ├── member(MEM)/                 one folder per area: <folder>(<CODE>)
│   │   ├── signup/                  optional topic folder
│   │   │   └── REQ-MEM-001.json     one file per requirement
│   │   └── REQ-MEM-007.json         a requirement with no topic
│   └── common(COM)/
│       └── REQ-COM-001.json
└── md/                              generated: mirrors source/, one .md per requirement
    └── member(MEM)/
        ├── README.md                the area's requirements at a glance
        └── signup/REQ-MEM-001.md
```

`assets/example/` holds a complete example of this tree with its rendered output.

### Ids

`REQ-<AREA>-<NNN>`: the area code (2 to 4 uppercase letters or digits) and a three digit
number that counts up within the area. Get the next free number with:

```bash
python3 <skill-dir>/scripts/render_spec.py docs/requirements --next-id MEM
```

An id is permanent. Never renumber, never reuse the number of a retired requirement, and
never move a requirement to another area. If a requirement turns out to belong to a different
area, it was about something else than first thought: retire it with a history entry that
names its replacement, and write the replacement in the right area.

### A requirement file

```json
{
  "id": "REQ-ORD-001",
  "title": "Cancel an order",
  "actor": "Member",
  "statement": "Member must be able to cancel their own order within 1 hour after payment.",
  "reason": "Cancellation requests by phone are the largest share of support calls.",
  "category": "functional",
  "priority": "must",
  "status": "agreed",
  "acceptance": [
    "An order cancelled within 1 hour of payment is refunded in full.",
    "After 1 hour the member can no longer cancel the order."
  ],
  "design_notes": [
    { "text": "Idea to expose cancellation as `POST /orders/{id}/cancel`.",
      "source": { "kind": "issue", "label": "GitHub issue #42", "ref": "https://github.com/example/shop/issues/42" } }
  ],
  "related": [{ "id": "REQ-ORD-003", "relation": "related" }],
  "history": [
    { "date": "2026-12-01",
      "change": "New.",
      "source": { "kind": "document", "label": "Customer request document v2", "ref": "docs/inbox/request-v2.pdf" },
      "by": "Kim" },
    { "date": "2026-12-08",
      "change": "Changed: \"until shipment\" became \"within 1 hour after payment\", because the warehouse starts picking after 1 hour.",
      "source": { "kind": "issue", "label": "GitHub issue #42", "ref": "https://github.com/example/shop/issues/42" },
      "by": "Kim" }
  ]
}
```

- `actor`: one name from `actors.json`. The statement must contain that name.
- `statement`: one sentence saying who must do what, with the condition, place, or limit when
  there is one. Use the wording of obligation that is natural in the document language
  ("must", "~해야 한다", "~できること"). State what is required, not how it is built.
- `reason`: why it is needed, when known. It is what lets someone later judge a change, and
  what a user story would put after "so that".
- `quality`: only for `nonfunctional`, one value from the checklist.
- `priority`: `must`, `should`, `could`, or `wont` (agreed to be out of this release).
  **Do not ask for it.** A priority is written when the people who decide say one, and
  that is seldom when the requirement is first told. Leave it out until then: the document
  shows it as not set, and a requirement is `agreed` with or without one. Write it when
  it shows in how the user speaks, then or in any later conversation: "this has to be in",
  "this one soon", "at least this" (raise it); "if there is time", "later is fine" (lower
  it); "not this time" (`wont`). Say in a line that you changed it. Do not pick one to fill
  the field, and do not set one because of what you think matters.
  What must be done before something else is not a priority but an order: record it under
  `related` with `depends`, which you may do from what the requirements themselves say.
- `phase`: optional. The key of the phase of the project plan (`phase1`, `phase2`) the
  requirement was agreed to be delivered in. Write it only when the material or the user
  says so; the plan (`write-project-plan-html`) reads it.
- `built`: optional, for a project whose code already exists. `state` is `built`, `partial`
  or `not_built`; `checked` is the date the code was looked at; `refs` lists the files the
  implementation was found in (required when `state` is `built` or `partial`). It says what the code does today, not what was agreed: a
  requirement read from code stays `unreviewed` until someone confirms it was meant. A
  source of kind `implementation` names the file a requirement was read from. Bringing an
  existing project in is the job of `extract-requirements`. When new work is implemented,
  `finish-implementation` fills it in as the last step. Setting `built` is not a change to
  the requirement and gets no history entry.
- `status`: `unreviewed` (found, not yet discussed), `reviewing` (under discussion), `agreed`
  (accepted by the people who decide), `on_hold`, `retired`. Set `agreed` when the
  user who decides asked for it or accepted it, in whatever words, or the material says it
  was agreed. Not for what you derived yourself and nobody spoke to.
- `acceptance`: observable facts that show the requirement is met. These are what a test
  specification will later verify. A sentence, or the proposed form of "Where a statement
  comes from" when the material does not give it.
- `decisions`: ids of the register items this requirement waits for or came from. The
  waiting ones are shown as its open questions. `waiting_on` of those items uses names from
  `stakeholders.json`.
- `design_notes`: optional. Ideas about how to build this that appeared in the material, each
  with its `source`. They are shown on the requirement with a note that they are not
  requirements. Omit the field when there are none; most requirements have none.
- `related`: `depends` (cannot be met without the other), `conflicts`, or `related`.
- `history`: one entry per change, oldest first. `change` says what changed, including the
  old wording when the statement changed. `source` says what the change is based on.
  Several entries of one day stay separate entries, because each has its own source; the page
  shows the date and the person once for the day.

The area and topic are not fields: they are where the file sits.

### Sources

A source is written out in place, with no id of its own:

- `kind`: `meeting`, `document`, `issue`, `email`, `chat`, `web`, `interview`, or `verbal`
- `label`: what a person would call it, with its date: "Weekly meeting, 2026-12-08"
- `ref`: where to find it, when it has an address: a path in the repository, a URL, an issue
  link. Leave it empty for things with no address, and make the label say who and when.

Write the same source the same way everywhere, so that searching for it finds every
requirement it affected.

When the source is something in one of the team's tools (a chat message, a wiki page, a mail
thread) and the project has working rules (`docs/rules/`), write `label` and `ref` the way
the rules say for that tool, so that every record points to such a source in the same form
and it can be opened again. `python3 <skill-dir>/../define-working-rules/scripts/rules.py cite <tool>`
prints it (for a chat, typically the link of the message with the date and who wrote it).
If the place is one that must not be shared, give the label and leave the address out.

### Project files

- `project.json`: `lang`, `title`, `summary`, `scope_in`, `scope_out`, `not_applicable`
  (qualities that do not apply, each with a `reason`, and `by` and `on`: who said so and when), `history` (one entry per piece of
  material reflected: `date`, `summary` of what it changed, `source`, `by`: the person in whose session the entry is
  made, under the name version control has for them, never the name of an AI tool), and
  `decisions_root` (the decision register, normally `docs/decisions`).
- `areas.json`: a list of `{ code, folder, name, scope, topics: [{ key, name }] }`. `folder`
  and topic `key` are short lowercase names used in paths; `name` is shown to readers.
- `actors.json`: a list of `{ name, description }`.
- `stakeholders.json`: a list of `{ name, answers }`, where `answers` says what kind of
  question goes to them. Actors and stakeholders are different lists: an actor is the subject
  of a requirement ("Member"), a stakeholder is someone you can ask ("Customer: legal team").
- `glossary.json`: a list of `{ term, definition, aliases }`. Add a term whenever the material
  uses a word of the subject matter that a newcomer would have to ask about, or two words for
  one thing.

Lists of open questions, the checklist coverage, and counts are not stored anywhere: the
script derives them from the requirement files and the decision register.

### Language

Write everything in the language the user asks for, or the one they write in. Labels come
from `labels/<lang>.json`; for a language with no file, add a `labels` object to
`project.json` translating every key of `labels/en.json`. Folder names, topic keys, and ids
stay in ASCII so that paths work everywhere.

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
