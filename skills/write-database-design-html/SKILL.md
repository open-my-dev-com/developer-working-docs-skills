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

Find the things the business keeps information about, and how they relate.

- **Entities.** Look for nouns in the requirements that have many instances, each
  distinguishable, about which something must be remembered: member, order, product. A value
  that only describes something else (an email address, a status) is an attribute, not an
  entity. Something the system does (cancel, notify) is not an entity either, though the
  record that it happened may be.
- For each entity write a `name` in the project's language, a stable lowercase `key`, a
  one-sentence `definition` that says what one instance is, optionally a `kind`
  (`master`, `transaction`, `association`, `history`, `reference`), and the `requirements`
  it comes from.
- **Every entity cites the requirements that ask for it.** One that none asks for is a gap:
  go back to step 2. The only exception is an association entity that resolves a
  many-to-many relationship, which follows from that relationship.
- **Relationships.** For each pair that is connected, say how many of each side relate to
  one of the other, and name the relationship with a verb.

`relationships.json` holds a list of:

```json
{ "key": "member_places_order", "a": "member", "b": "order",
  "a_card": "1", "b_card": "0..N", "verb": "places",
  "requirements": ["REQ-ORD-001"] }
```

`a_card` is how many `a` there are for one `b`; `b_card` is how many `b` for one `a`. Each is
`1`, `0..1`, `0..N` or `1..N`. The example reads: one member places zero or more orders, and
an order is placed by exactly one member. Ask the user about every optional or mandatory end
you are not sure of; "can an order exist without a member?" is a business question. A
relationship cites its requirements like an entity does.

Many-to-many relationships are fine at this stage. Leave them as they are.

Render, show the user the Conceptual tab, and ask them to confirm it. This is the stage a
customer can read, so it is the cheapest place to find a misunderstanding.

## 4. Logical stage

Add the attributes and make the model sound.

- **Attributes.** For each entity list what must be known about one instance. Each has a
  `key`, a `name`, a logical `type` (`identifier`, `text`, `integer`, `decimal`, `date`,
  `datetime`, `boolean`, `code`), an optional `length` (`"100"`, `"12,2"`), and
  `required`, a `definition` that says what the value is, and the `requirements` that ask
  for it. Add a `rule` for a business rule on the value.
- **An attribute of type `code` points to a code set and lists no values.** A closed list
  of values (a status, a type, a reason) is written once for the whole project, in the code
  definitions under `docs/design/codes/` (the `write-code-definitions-html` skill), because
  the same list written in the database, on a screen and in an API ends up three different
  lists. Give the attribute `"code_set": "<key of the set>"`. If the set does not exist yet,
  write it with that skill first: this is the point where most sets are created, unless a
  requirement already stated the values. The renderer reads the values from the set (the
  stored value where the set gives one, otherwise the code) and shows them with the name of
  the set. It refuses a set that does not exist, and an attribute that lists `values`
  itself. A code attribute without `code_set` is a warning while the logical stage is a
  draft and the project has no code definitions, and an error otherwise. After adding or
  changing a pointer, render the code definitions again so that their "used in" list is
  current.
- **An attribute does not inherit the entity's requirements.** That a requirement asks for
  members does not mean it asks for a member's birthday. Cite, for each attribute, the
  requirement that needs that fact; if there is none, it is a gap. Identifiers and foreign
  keys are the exception: they follow from the model and need no requirement.
- **Identifier.** Mark the attribute or attributes that identify one instance with
  `"identifier": true`. Prefer an identifier that never changes and carries no meaning; list
  natural candidates such as an email address in `alternate_keys` instead.
- **Foreign keys.** A relationship becomes an attribute on the "many" side with
  `"references": { "entity": "member", "attribute": "member_id" }`. When the referenced
  identifier has several attributes, give those referencing attributes the same
  `"fk": "<label>"` (on the attribute, or inside `references`) so they form one key. Set `"identifying": true` on a relationship when
  the child's identifier contains the parent's.
- **Resolve every many-to-many relationship** with an association entity of `kind`
  `association`: add the entity, add its two relationships, and put
  `"resolved_by": "<entity key>"` on the original relationship, which stays as the
  conceptual view.
- **Do not put physical concerns here**: no data types of a DBMS, no table names, no
  indexes, no audit columns.

### Normalize, and write down how

For each entity:

1. Write down the functional dependencies: which attributes determine which.
2. Check the normal forms in order and fix what fails.

| Form | The entity fails it when | Fix |
|---|---|---|
| 1NF | An attribute holds several values or a repeating group | Move the repeating part to its own entity |
| 2NF | A non-key attribute depends on only part of a composite identifier | Move it to the entity that part identifies |
| 3NF | A non-key attribute depends on another non-key attribute | Move it to the entity the other attribute identifies |
| BCNF | Some attribute set that is not a candidate key determines another attribute | Split so that every determinant is a candidate key |
| 4NF | Two independent multi-valued facts are stored in one entity | Give each fact its own entity |

Bring every entity to **3NF at least and check BCNF**. Go to 4NF or beyond only where an
independent multi-valued fact actually shows up. An attribute that looks redundant but is a
fact of its own is not a violation: the unit price on an order item is the price at the time
of ordering, not a copy of the product's price. Say so in the record.

Record the result in the entity's `normalization`:

```json
{ "form": "BCNF",
  "dependencies": [ { "determinant": ["order_no", "line_no"],
                      "dependents": ["product_id", "quantity", "unit_price"] } ],
  "steps": [ { "violated": "2NF",
               "problem": "The order date was kept on each item, but it depends on the order number alone, a part of the key.",
               "change": "Moved to Order." } ] }
```

`steps` is the history of what was wrong and what was done, so that a later reader knows why
the model is split as it is. Write a step only for a violation that really existed in an
earlier draft; an entity that was right from the start has no steps, and that is normal. An entity left below 3NF needs an `exception` with the reason;
the renderer refuses it otherwise.

Render, show the Logical tab, and ask the user to confirm.

## 5. Physical stage

### The DBMS comes from the architecture

The physical stage needs a DBMS **and its version**, and this skill does not choose them.
The renderer reads them from the system architecture: the `database` component in
`docs/design/architecture/source/components.json`. Do not repeat the product or the version in this
design's `project.json`; a value that differs from the architecture is an error.

- No architecture design yet, or its database is still waiting for a decision: the physical
  stage cannot start. Say so, and that it waits for the architecture.
- The architecture has several databases: say which one this design is for,
  `"dbms": { "component": "<component key>" }`.
- A project with no architecture design at all (a small tool, an existing system) may give
  `dbms.product`, `dbms.version` and `dbms.source` (an object: `{ "label": "Kim, 2026-12-05" }`) in `project.json` instead. Ask the user
  for them; do not pick them.
- When the physical stage is confirmed, record what it was confirmed for:
  `"stages": { "physical": { "status": "confirmed", "dbms": "PostgreSQL 17", ... } }`. If the
  architecture later changes the product or the version, the renderer refuses the
  confirmed stage: set it back to draft and review every type and every piece of syntax.

### Look it up for that version

Types, limits and syntax differ between products and between versions of one product. What
you remember is not good enough. Before choosing, read the documentation **of that
version**, and record what you looked up in `project.json`:

```json
"dbms": { "checked": [
  { "what": "Identity columns (GENERATED ... AS IDENTITY) instead of serial",
    "ref": "https://www.postgresql.org/docs/17/ddl-identity-columns.html", "on": "2026-12-05" },
  { "what": "timestamptz for points in time; identifier length limit of 63 bytes",
    "ref": "https://www.postgresql.org/docs/17/datatype-datetime.html", "on": "2026-12-05" } ] }
```

Record every choice that depends on the version: how keys are generated, date and time
types, text and binary types, JSON, the length limit of names, reserved words. Do not use a
type or a feature the vendor has deprecated when a current one exists. Without web access,
register a question in the decision register for someone who can look it up; the physical
stage does not start on guesses.

### Tables, columns and indexes

For that product and version:

- **Names.** Follow the usual convention of that DBMS for case, length and reserved words,
  write the rule into `project.json` under `naming.rule`, and set `naming.max_length` to the
  product's limit so that the renderer checks it. The logical name stays beside the physical
  one everywhere.
- **Columns.** Map every attribute to a column in `physical.columns`, in the order the table
  should have. A column has `attribute` (the attribute key), `name`, `type`, `nullable`, and
  optionally `default`, `options` (text placed after the type, such as an identity or
  auto-increment clause) and `comment`. Leave `comment` out for a column that has an
  attribute: the attribute's name is used. A column with no attribute behind it, such as a
  creation timestamp, has no `attribute`; it must say in `comment` what it is for and name
  the `convention` or the `requirements` that ask for it. An attribute deliberately left
  without a column goes into `physical.omitted` with the reason, as an object of
  attribute key and reason: `"omitted": { "age": "Derived from birth_date." }`.
- **Keys.** The primary key follows from the identifier attributes; `physical.primary_key`
  (a list of column names) overrides it when the table's key differs. A reference says what
  happens to the row when its owner is removed with `on_delete` inside `references`
  (`"references": { "entity": "order", "attribute": "order_no", "on_delete": "CASCADE" }`),
  in the product's own words; ask the user, do not choose it.
- **Indexes.** An index has `name`, `columns`, `reason`, and `"unique": true` when it also
  enforces uniqueness. Add an index only for a way of reading the data that a requirement implies,
  a few rows out of many, and say in `reason` which reading that is. Primary keys and unique
  keys are indexed already. An index costs on every write.
- **Denormalization.** Only for a measured or clearly foreseeable need. Record `what`,
  `reason` and `cost` in `physical.denormalization`; the cost is what must now be kept
  consistent by hand.

### What differs between products

Everything that differs between products (types, keys that count up, defaults, time
columns, partitions, table options, extra statements) is written into the design in that
product's own syntax. **Before writing a physical definition, read
`references/physical.md`, "What differs between products"**: it says where each of these
goes in the source and what the renderer does with it.

### How many rows

Every table says about how many rows it will hold, to the order of magnitude, with who said
so; indexes and partitioning are judged by it. **Read `references/physical.md`, "How many
rows", before asking**: it has the question to put, the `volume` fields and what follows
from a large table.

### Run the DDL

If a database of that product is at hand, run `database.sql` against an empty database, fix
what it rejects, and record the run in `project.json`:

```json
"ddl_run": { "on": "2026-12-08", "against": "PostgreSQL 17.2", "result": "passed" }
```

`against` is the product and the exact version it was run on. When that is not the target
version, say so in `note`. When no database is at hand, leave `ddl_run` out: the document
then says the DDL has not been run, which is true. Never record a run that did not happen.
A stage whose DDL failed cannot be confirmed.

Render, show the Physical tab, and ask the user to confirm.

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

## Entity file

One file per entity under `source/<area>/`, holding all three stages: the definition and
requirements (conceptual), `attributes` and `normalization` (logical), `physical` (table,
columns, indexes, checks, options, statements, volume). **Read `references/source.md`,
"Entity file", before writing one**: it has a whole file as an example.

## project.json

- `title`, `summary`, `lang`.
- `requirements_root`: where the requirements specification is, normally
  `docs/requirements`. With it, the Traceability tab shows requirement titles and finds the
  agreed requirements the design does not reflect.
- `stages`: for each of `conceptual`, `logical`, `physical` a `status`, and when confirmed
  `confirmed_by` and `confirmed_on`.
- `dbms`, `ddl_run` and `naming`: see the physical stage. `architecture_root`: normally
  `docs/design/architecture`.
- `codes_root`: normally `docs/design/codes`, the code definitions that `code_set` points into.
- `decisions_root`: normally `docs/decisions`, the decision register. Proposals and
  questions are read from there.
- `areas`: `code`, `folder`, `name` for each area that has entities.
- `conventions`: rules that apply across tables, each with `key`, `rule` and `requirements`.
- `no_data`: requirements that need no data, each with `id` and `reason`.
- `layout.pins`: optional, `{ "<entity key>": <column number> }`, to fix an entity's column
  in the diagrams when the automatic layout puts it badly. Columns count from 0 at the left.
- `history`: one entry per change: `date`, `stage`, `summary`, `source` (`kind`, `label`,
  `ref`), `by`. The source is what the change was based on: a requirement, a discussion
  record, the architecture design.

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

## Language

Write names, definitions and reasons in the language of the requirements. Set `lang` in
`project.json`; labels exist for `en`, `ko` and `ja`. For another language, give every label
in a `labels` object in `project.json`, using `labels/en.json` as the list of keys. Keys,
table names and column names stay in ASCII.

One document, one language. Everything a person reads is in the language of
`project.json` (`lang`); ids, keys, codes, names of products and technologies, and names
in code or in the database stay as they are. Material in another language is taken over in
the document's language, not pasted.

The renderer warns about text that is probably in another language (letters of another
script, a sentence with no letter of the document's language). It cannot judge wording. A name that stays as it is written (a product, a brand, a term of the customer) is listed under `keep_as_written` in `project.json`, and the warning leaves it alone.
So after writing or changing the document, read the rendered result once only for
language, apart from checking the content: mixed languages, a term written two ways, a
sentence translated word for word. Where the tool can start a separate agent, give this
reading to one that did not write the document, with the rendered Markdown and the
language; correct what it reports in the source and render again. In Claude Code the
plugin brings this reader as the agent `dev-docs:language-reviewer`.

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
