---
name: write-database-design-html
description: Designs a relational database from the requirements specification in three stages, conceptual (entities and relationships), logical (attributes, identifiers, normalization) and physical (tables, columns, types, indexes, DDL for the chosen DBMS), keeping one source under docs/design/database/source and rendering it to a self-contained HTML document with ER diagrams, Markdown, and a .sql file. Every entity traces back to requirement ids, each stage is confirmed by the user before the next begins, and the normalization of each entity is recorded. Use whenever the user wants a database design, a data model, an ERD, entity or table definitions, normalization, or DDL derived from requirements, or wants an existing design under docs/design/database updated after requirements changed. Not for writing requirements, and not for choosing the DBMS, which comes from the system architecture design.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Database design

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

A database design is derived, not invented. Every entity, attribute and column exists
because a requirement asks for its data, and a developer must be able to see at a glance
what is stored, how it is keyed, and why it is split the way it is.

**Nothing enters the design because it is "usually there".** A name column, a deletion flag,
a created-by column: each may well be needed, and each costs work to build, fill and keep
correct. Whether it is needed is the user's decision, not the designer's. You may recommend;
you do not add. When the requirements do not cover something the design needs, the way
forward is to get the requirement, not to fill the gap.

The design goes through three stages. Each adds detail to the same model and nothing is
written twice:

| Stage | Decides | Independent of the DBMS |
|---|---|---|
| Conceptual | Entities, what they mean, how they relate | Yes |
| Logical | Attributes, identifiers, foreign keys; normalization | Yes |
| Physical | Tables, columns, data types, constraints, indexes, DDL | No |

Normalization belongs to the logical stage. Denormalization, when there is a reason for it,
belongs to the physical stage and is recorded with its reason and its cost.

## Single source of truth

One folder holds the design, one file per entity. Each entity file carries its conceptual
definition, its logical attributes and its physical table together, so a change is made in
one place and shows up in every stage.

```text
docs/design/database/
├── database.html        generated: the whole design, one tab per stage
├── database.md          generated: index with ER diagrams
├── database.sql         generated: DDL, once the physical stage has started
├── source/              the only place to edit
│   ├── project.json
│   ├── relationships.json
│   ├── member(MEM)/
│   │   ├── member.json
│   │   └── delivery_address.json
│   └── order(ORD)/
│       └── order.json
└── md/                  generated: one Markdown file per entity
```

Never edit a generated file. Edit `source/`, then render:

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/database            # write everything
python3 <skill-dir>/scripts/render_spec.py docs/design/database --check    # validate only
```

`<skill-dir>` is the folder this file is in. Area folders are named `<folder>(<CODE>)` and
use the same area codes as the requirements specification, so that `REQ-ORD-…` requirements
and the `order(ORD)` entities sit side by side.

## Workflow

1. Read the requirements and the existing design
2. Find what the requirements do not cover, and get it decided
3. Conceptual stage, then the user confirms it
4. Logical stage, then the user confirms it
5. Physical stage, once the DBMS is known, then the user confirms it
6. Render and report

Step 2 is not done once. Gaps show up at every stage: at the conceptual stage it is whether
a thing must be remembered at all, at the logical stage which facts about it, at the
physical stage how much of it and how it is read. Go back to step 2 whenever one appears.

A stage is `not_started`, `draft` or `confirmed` in `project.json`. The renderer refuses a
logical stage that starts before the conceptual one is confirmed, and a physical stage that
starts before the logical one is confirmed. Do not set a stage to `confirmed` yourself: show
the user the rendered stage, and record their confirmation with their name and the date.

When requirements change after a stage was confirmed, change the source, add a history
entry, and set the affected stage back to `draft` until the user has confirmed it again.
When later stages have already started, mark the stage as reopened
(`"conceptual": { "status": "draft", "reopened": "2026-12-11" }`) and set the later stages
back to `draft` as well; they are confirmed again in order.

## 1. Read

Get the requirements from the lookup of `find-dev-docs`, not by opening every file:
`devdocs.py requirements` prints the areas, the actors, the glossary and every requirement in
a line with its status; `devdocs.py requirements ORD MEM` (area codes or ids) prints those
requirements in full, without their history. Read the list whole, then take in full the
areas this design touches. When the lookup is not available, read `docs/requirements/source/`.

- **Design from what is agreed.** A requirement that is `unreviewed`, `reviewing` or `on_hold`
  may still change. Do not build on it unless the user asks; the renderer warns for every
  entity that rests on one.
- **Use the glossary's words** for entity and attribute names. Two names for one thing in the
  data model is how the same data ends up stored twice.
- **Pick up design notes.** Requirements may carry `design_notes`: ideas about how to build
  it that were set aside for this stage. They are suggestions, not decisions.
- If `docs/design/database/source/` exists, you are continuing a design, not starting one.
  `render_spec.py docs/design/database --brief` prints every entity with its attributes and
  columns by name and every relationship; read that list whole, so that you do not add what
  exists under another name. `--brief KEY ...` prints those entities in full with the
  relationships that touch them: take in full what you will change and what it joins. Read
  every file only for work that is about the whole design: starting a stage, normalising,
  confirming a stage, or a review the user asks for.

## 2. Get the gaps decided

Requirements are written for what the system must do, so they rarely say everything the
data model needs. Before designing a stage, list what is missing for it:

- **Things and facts.** Is this a thing the system must remember? Which facts about it:
  a delivery address has a postal code, but is a recipient name kept, a phone number?
- **Rules.** Must a value be unique? May it be empty? Can it change after it is set?
- **Lifetime.** Can it be deleted, or only hidden? How long is it kept, and what happens to
  it when its owner leaves?
- **History.** Is only the current value needed, or what it was before?
- **Recording.** Must it be known who created or changed a row, and when?
- **Volume and use** (physical stage). How many rows, and by what is the data looked up?

Then get each one decided, in this order of preference:

1. **Interview and record.** Ask the user, one question at a time, the way the
   `discuss-requirements` skill describes when it is available. Have the answers reflected
   with `write-requirements-spec-html`, so that each decision becomes a requirement with an
   id and the conversation as its source.
   The design then cites that id like any other. If those skills are not available, ask in
   the conversation and tell the user that the answers should go into the requirements.
2. **Recommend, do not decide.** Where there is a common practice, say so as a
   recommendation with what it is for and what it costs: "Tables like this usually record
   when a row was created. It helps when investigating a problem, and costs one column that
   must be filled on every insert. A: record it. B: leave it out." The user's choice is the
   decision.
3. **When the user cannot answer**, register a question in the decision register (see
   "When the answer is not known yet" below). Do not design that part on a guess.

**A rule that applies to many tables** (record the creation time everywhere, never delete
rows physically) is a requirement too, usually in the common area. Record it once in
`project.json` under `conventions`, with the requirement behind it, and let columns name the
convention:

```json
"conventions": [ { "key": "audit",
                   "rule": "A table that records money keeps when each row was created.",
                   "requirements": ["REQ-COM-004"] } ]
```

**When the user wants the database quickly** and the requirements are still thin, do not
skip this step; shorten it. Ask only what the first tables cannot be built without (what is
stored, what identifies it, what must never be lost), record the answers the same way, and
design that much. An hour of questions is cheaper than a table built on a guess.

This skill never edits `docs/requirements/`.

### Proposals

Sometimes it helps the user to see a recommendation in the document before deciding. Then,
and only then, register a proposal in the decision register with the `track-decisions` skill
(what you recommend in plain words, why, who approves; `raised.doc` is `database`) and put
the item into the source with the proposal's id:

```json
{ "key": "deleted_at", "name": "Deleted at", "type": "datetime",
  "definition": "When the order was hidden from lists.",
  "decisions": ["DEC-014"] }
```

An entity, an attribute, a relationship or a physical column can wait on a proposal. While
the proposal waits, the item is shown in a marked list at the top of its stage, stays out of
the diagrams and out of the DDL, and **blocks the confirmation of its stage**. It ends in
one of two ways: the proposal is approved, becomes a requirement, and the item cites that
requirement; or it is rejected and the item is removed. Never leave a proposal in by
default, and never register proposals in bulk to get a draft out.

### When the answer is not known yet

When the user cannot say something the design depends on (may an order be deleted at all,
how long is a value, can one member have two addresses with the same name), do not guess.
Register a question with the `track-decisions` skill, with who has to answer, and list its
id under `decisions` at the entity, attribute, relationship or column it concerns. The item
stays in the design, is marked "?", and its stage cannot be confirmed while the question
waits. When the answer comes, settle the item in the register, have the requirement
written, and bring the design in line with it.

## 3. Conceptual stage

Read `references/stage-conceptual.md`: how the entities and their relationships are found from the requirements, and
what each has to say. The stage is done when the user has seen it rendered and confirmed it.

## 4. Logical stage

Read `references/stage-logical.md`: the attributes and their logical types, the keys, and how each entity is
normalized and the result written down. It starts when the conceptual stage is confirmed, and is done when the user
has confirmed it.

## 5. Physical stage

Read `references/stage-physical.md` first, then `references/physical.md` for what differs between products and for
the number of rows. The DBMS and its version come from the system architecture and are not chosen here; types,
limits and syntax are looked up for that version and not written from memory. It starts when the logical stage is
confirmed and the DBMS is known, and is done when the user has confirmed it.

## 6. Render and report

Render, and deal with every message:

- An **error** stops the render: fix the source.
- A **warning** names something to look at: a proposal waiting for a decision, an entity
  resting on a requirement that is not agreed, a relationship with no foreign key, an agreed
  requirement that nothing in the design reflects.

A requirement that needs no data (a response time, a supported browser) goes into
`project.json` under `no_data` with the reason, so that the Traceability tab shows it was
considered rather than missed.

Tell the user where the files are, which stage is in which state, what you asked and what
was decided, which proposals wait for their decision, and which warnings remain and why.

## The source

**Before you write or change a file of the source, read the file that describes it, and do not write a field
from memory.** `references/project.md`: what an entity file holds across the three stages, and `project.json`.
`references/source.md`: every field of an entity. `references/language.md`: the language of names, definitions and
reasons, before you write any text.

## When the requirements do not say enough

Designing tables shows what the requirements leave out: what identifies a thing, whether history is kept, what may never be lost, how much there will be. That is normal: some gaps only show when the work is done in earnest. Going back
is part of the work, not a failure of it, and it follows one path so that nothing is
decided in the wrong place:

1. **Stop on that point.** Do not settle it here as a matter of table design; what must be
   true whichever way it is done here is a requirement. Go on with the parts that do not
   depend on it.
2. **Have it settled as a requirement.** A requirements conversation with
   `discuss-requirements`, saying which place raised it (the entity and attribute, such as `order.cancelled_at`), then reflected with
   `write-requirements-spec-html`. This skill never edits `docs/requirements/`.
3. **If nobody can answer yet**, register the question (`track-decisions`) and list its id
   under `decisions` at the place that waits for it. The entity shows the question and its stage cannot be confirmed meanwhile.
4. **Come back and cite it.** The entity or attribute names the requirement id.
5. **Look at what else it touches.** A requirement that was added or changed for this work
   may be named elsewhere: `devdocs.py impact <REQ id>` of `find-dev-docs` lists the
   places. Tell the user; each is carried through by the skill that owns it.

## When a requirement changed

A database design rests on the requirements it names. When one of them changes or is retired after
a stage was confirmed, the places that name it may no longer be right. The `find-dev-docs` skill
lists them (`devdocs.py impact <REQ id>`, `devdocs.py stale`); they also show in the index at
session start. Carry the change through here, place by place.

Follow `references/situations.md`, "When a requirement changed": read what changed, go
through the places with the user, change what is agreed in every stage it reaches, and
confirm again only on the user's word. Never move a confirmation date on your own to clear
the list.

**Whenever this document is confirmed, the first time too**, record which state of its
requirements it was confirmed against, if the `find-dev-docs` skill is available:

```bash
python3 <find-dev-docs skill dir>/scripts/devdocs.py seen database
```

It writes `requirements_seen` into the source (each requirement named, with the number of
changes it has had). With that record, a later change is told from an earlier one exactly,
also when both happen on the same day. Without it only the dates can be compared, and a
change on the day of the confirmation is listed as one to look at.


## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats; this
document is the kind `database`). When a format applies or the customer has one, follow
`references/situations.md`, "When the customer has its own format". With no company
format, the document rendered here is the deliverable.

## Written to be read

People build from this document, so it has to be read, not only complete. Detailed does not
mean long paragraphs: a cell that lists ten things in one run of text is not read, and a
change to one of them cannot be seen.

- One statement per entry: a sentence or two. The renderer refuses a paragraph over 300
  characters in the source.
- Particulars go one by one, as separate entries or list items, not strung together with
  commas and brackets.
- Say a thing once, in the place it belongs, and refer to it from elsewhere.
- An id of another document is never left alone. The renderer writes the name with the id
  in brackets, "Cancel an order (REQ-ORD-002)", for a requirement or a register item it
  can read, in running text as well. Write only the id in the source; do not type the name
  beside it, it would go stale.

## What not to do

- Do not start the physical stage without a DBMS and version from the architecture design
  or the user.
- Do not add an entity, attribute, column or index because it is usually there or will
  probably be needed. Recommend it, and add it when the user has decided.
- Do not cite a requirement that does not actually ask for the item, to get past the check.
- Do not decide a business rule (uniqueness, optionality, retention) yourself.
- Do not edit `docs/requirements/`, and do not edit generated files.
- Do not mark a stage confirmed without the user's confirmation.
