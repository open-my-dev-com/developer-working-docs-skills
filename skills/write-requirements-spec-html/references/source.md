# Step 6: the source files

Where each file is and what each field holds. Read it before you write or change a file under `source/`.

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

## Contents

- Ids
- A requirement file
- Sources
- Project files
- Language

## Ids

`REQ-<AREA>-<NNN>`: the area code (2 to 4 uppercase letters or digits) and a three digit
number that counts up within the area. Get the next free number with:

```bash
python3 <skill-dir>/scripts/render_spec.py docs/requirements --next-id MEM
```

An id is permanent. Never renumber, never reuse the number of a retired requirement, and
never move a requirement to another area. If a requirement turns out to belong to a different
area, it was about something else than first thought: retire it with a history entry that
names its replacement, and write the replacement in the right area.

## A requirement file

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
  comes from" (`questions.md`) when the material does not give it.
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

## Sources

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

## Project files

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

## Language

Write everything in the language the user asks for, or the one they write in. Labels come
from `labels/<lang>.json`; for a language with no file, add a `labels` object to
`project.json` translating every key of `labels/en.json`. Folder names, topic keys, and ids
stay in ASCII so that paths work everywhere.
