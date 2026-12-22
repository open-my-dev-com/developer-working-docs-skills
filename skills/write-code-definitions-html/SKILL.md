---
name: write-code-definitions-html
description: Writes and maintains the code definitions of a project under docs/design/codes/, the one place where every closed list of values (a status, a type, a category, a reason, any enum) is written down. Each code set has its nature, the requirements or decisions it comes from, and per value the code programs exchange, the value the database stores when that differs, the name people see, the meaning, and whether it is in use or retired; a state also lists the changes that are allowed. The database, screen and API designs point to a set by its key instead of listing values, and the document shows where each set is used. Use this skill when a design needs a status, type or other fixed list of values, when the user asks for a code table, code list, enum definition or common codes, when a value is added, renamed or retired, or when another design skill reports that a code set is missing. Rendered to HTML and Markdown.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Code definitions

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

`<skill-dir>` in the commands below is the folder of this skill, the one this file is in.

A code set is a closed list of values a field can take: the status of an order, the type of
a member, the reason for a cancellation. The same list is needed by the database (what is
stored), by the screens (what is shown and offered) and by the APIs (what is exchanged).
When each document writes the list itself, they drift: the database has `PD`, the API says
`PAID`, one screen shows "Paid" and another "Payment complete", and a value added in one
place is missing in the others. So the list is written once, here, and every other design
points to it:

```json
{ "key": "status", "name": "Status", "type": "code", "code_set": "order_status" }
```

The renderers of the database, screen and API designs read the values from the set, refuse
a set or a code that does not exist, and refuse a list written in their own document.

## What belongs here

- Every list of values that is fixed by the design: changing it means changing the system.
  All of them, including small ones with two values. A flag that is only yes or no is a
  boolean, not a code set.
- **Not** data that users maintain while the system runs (product categories an
  administrator adds, departments, rooms). That is a master table: an entity of the
  database design.
- **Not** values that belong to one interface alone and are never stored or shown as
  business data (a sort order `asc` / `desc`, a response format). Those stay in the API
  design as `enum`.
- Error codes of the APIs stay in the API design, and messages in the screen design.

## When a set is written

- When a requirement states the values ("an order is paid, being picked, shipped or
  cancelled"): as soon as the requirement is agreed.
- Otherwise at the logical stage of the database design, when an attribute of type `code`
  appears. The database skill stops there and sends you here.
- Later, whenever a screen or an API needs a list that no set holds yet.

## The values are not yours to decide

A code set is derived, like every design here. Which values exist, what each means and how
a state may change come from the requirements, a settled decision, or a standard the
project adopted.

- **Stated**: a requirement or a decision names the values. Cite it in `requirements` or
  `decisions`.
- **Defined outside**: a standard (ISO 3166 country codes) or another system's interface
  defines them. Name it in `origin` and take the values from it, not from memory: read the
  source the user gives, or ask for it.
- **Not stated**: the material says "status" and not which. Do not fill the list with the
  usual ones. Ask the user; when they cannot say, register a question in the decision
  register (`track-decisions`, with `raised.doc` `codes`) and list its id under `decisions` of the set. To show a
  recommendation, register a proposal and list its id at the set or at the single value it
  concerns. A set that waits for a decision cannot be confirmed.

Three things are yours to propose, and you say that they are proposals when you deliver:
the `key` of the set, the `code` of each value when nobody has fixed one, and the wording of
`meaning`. The `name` people see is the customer's word: take it from the requirement, the
glossary or the user.

## Workflow

1. Find what exists
2. Write or change the set
3. Point the other designs to it
4. Render
5. Verify, then deliver

## 1. Find what exists

Read `docs/design/codes/source/sets/` first. A list that is already there under another
name must not be written twice: point to the existing set. Two lists that look alike and
mean different things (the status of an order and the status of a payment) are two sets.

Read the requirements and decisions the list comes from, and the glossary of the
requirements for the words the customer uses.

## 2. Write the set

One file per set, `docs/design/codes/source/sets/<key>.json`:

```json
{
  "key": "order_status",
  "name": "Order status",
  "nature": "state",
  "areas": ["ORD"],
  "definition": "How far an order has progressed, from payment to shipment or cancellation.",
  "requirements": ["REQ-ORD-001", "REQ-ORD-004"],
  "decisions": [],
  "status": "draft",
  "values": [
    { "code": "PAID", "name": "Paid",
      "meaning": "The payment was received and nothing has been picked yet." },
    { "code": "PICKING", "name": "Picking",
      "meaning": "The warehouse has started collecting the goods." },
    { "code": "SHIPPED", "name": "Shipped",
      "meaning": "The goods were handed to the carrier." },
    { "code": "CANCELLED", "name": "Cancelled",
      "meaning": "The order was cancelled and will not be shipped." }
  ],
  "transitions": [
    { "from": "", "to": "PAID", "when": "The order is placed and the payment succeeds." },
    { "from": "PAID", "to": "PICKING", "when": "A warehouse worker starts picking." },
    { "from": "PICKING", "to": "SHIPPED", "when": "The shipment is registered." },
    { "from": "PAID", "to": "CANCELLED", "when": "The member or staff cancels before picking starts." }
  ],
  "history": [ { "date": "2026-12-11", "change": "New.", "by": "Kim" } ]
}
```

- `key`: lowercase letters, digits and underscores; the file is named after it. It never
  changes once another document points to it.
- `name`: what the list is called, in the language of the project.
- `nature`: what kind of thing the values tell.
  - `state`: where something is in its life. The value changes over time by rules.
  - `classification`: what kind something is. It is given once and normally stays.
  - `reason`: why something happened (a cancellation reason, a rejection reason).
  - `other`: none of these; the definition then says what the values tell.
- `areas`: which parts of the business mainly use the set, as the area codes of the
  requirements specification (`ORD`, `MEM`). More than one is normal: a member status that
  the order area checks before accepting an order is `["MEM", "ORD"]`, the area that owns
  it first. A set the whole system uses takes the common area. The document shows each area
  by its name, lists the sets with their areas, and finds a set by area in the search. Take
  the areas from where the requirements that state the set belong and from where it is
  used; the renderer refuses a code that is not an area of the requirements. A draft
  without `areas` gets a warning and cannot be confirmed.
- `definition`: one or two sentences on what the list expresses and of what.
- `requirements`, `decisions`, `origin` (`{ "name", "ref" }`): where the set comes from. At
  least one of them; a draft without any gets a warning and cannot be confirmed.
- `rule`: optional, a rule on the set as a whole that no single value holds.
- `values`, in the order they are shown and offered. Each has:
  - `code`: the value as programs exchange it (in an API, in code). Text, even for digits.
    **At least two characters**: write `PAID`, not `P`. A one-character value tells a
    reader of a table or a log nothing and is easily mixed up with another, and the saving
    in storage does not matter. The renderer refuses shorter ones.
  - `stored`: only when the database keeps another form than the code, which happens when
    an existing database must be kept as it is. Then every value of the set gives it, and
    the same minimum length holds. When the database stores the code itself, which is the
    normal case, leave `stored` out everywhere. Do not introduce a second form without a
    reason the user gave: one form is easier to keep right.
  - `name`: the word people see on a screen, in a report, in a message.
  - `meaning`: when something has this value, in a sentence a builder can test. Not a
    repetition of the name.
  - `status`: `in_use` (default) or `retired`, with `retired_on`. `note` for anything else a
    builder must know about the value.
- `transitions`, for a `state`: every change that is allowed, as `from`, `to` and `when`.
  `from` is empty for the value something starts with. A change that is not listed is not
  allowed, so list them all, including the ways into an end state. Take them from the
  requirements and business processes; a change nobody stated is a question, not a row.
  A state without `transitions` gets a warning.
- `status`: `draft` or `confirmed`, with `confirmed_by` and `confirmed_on` as the user
  reports them. Never confirm a set yourself.
- `history`: what changed, when and by whom, one entry per change.

`docs/design/codes/source/project.json` holds the document itself:

```json
{
  "title": "Online shop: code definitions",
  "lang": "en",
  "summary": "The closed lists of values the shop uses.",
  "history": [
    { "date": "2026-12-11", "summary": "First version: order status and member status.",
      "source": { "kind": "requirement", "label": "Requirements specification, area Order" },
      "by": "Kim" }
  ]
}
```

`requirements_root`, `decisions_root`, `database_root`, `screens_root` and `api_root` only
when those documents are not under `docs/`. `areas` (`[{ "code": "ORD", "name": "Order" }]`)
only in a project without a requirements specification, which otherwise supplies them. `code_min_length` only when the project must
keep shorter values of a system that already exists (for example `1` for one-character
status columns of a database that is taken over); set it because the user said so, with the
reason in the history, never to get a short code of your own through. `labels` for a language without a file in
`labels/` (take the keys from `labels/en.json`).

### Changing a set later

A code value ends up in stored data, in other systems and in people's heads. So:

- **A value is never deleted and its `code` never changes** once the set was confirmed.
  A value that is no longer given to new data is `retired`: the database and the display
  items keep it, since old data has it; input items and API requests stop offering it.
- **A code is never reused** for another meaning.
- **A `name` may change**; every screen then shows the new word, which is the point.
- **A new value** is added where it belongs in the order. Check `transitions`: how is the
  new state reached and left?
- Add an entry to the set's `history`, and to the history of `project.json` with its
  source. After a change, render this document and every design that points to the set
  (the "used in" list says which), and tell the user which screens and APIs now behave
  differently. A confirmed design that points to a changed set needs to be looked at again
  by its owner: `devdocs.py stale` of `find-dev-docs` lists those places with what is
  different, and keeps listing them until `devdocs.py seen` records that they were looked at.

## 3. Point the other designs to the set

Replace any list written in another design by a pointer. The owning skill describes the
details; in short:

| Design | Pointer | What it gets from the set |
|---|---|---|
| Database (`write-database-design-html`) | attribute: `"type": "code", "code_set": "<key>"`, no `values` | stored values (or codes) with names, retired ones marked |
| Screen (`write-screen-design-html`) | item: `"code_set": "<key>"`; `values` only for the `tone` of a code; `options` only for choices outside the set, such as All | the word shown per code; the choices offered |
| API (`write-api-design-html`) | request or response item: `"code_set": "<key>"`; `enum` only to narrow to the codes this API uses | the codes |

When you move an existing list here, compare the copies first. Where they differ (another
code, another word, a value missing in one), that is a finding: show the user the
difference and ask which is right. Do not pick one silently.

## 4. Render

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/codes
```

```text
docs/design/codes/
├── codes.html            all sets: values, allowed changes, where each is used
├── codes.md              index
├── md/<key>.md           one file per set
└── source/               the only place to edit
    ├── project.json
    └── sets/<key>.json
```

`--check` validates and writes nothing; `--no-md` writes only the HTML. Errors stop the
render and name what to fix. Never edit the generated files.

The "used in" list of each set is collected from the other designs at render time. Render
this document again after a database, screen or API design started or stopped pointing to a
set.

## 5. Verify

- Every set says where it comes from, and every value of it can be found there.
- No two sets hold the same list; no list is still written in a database, screen or API
  design (their renderers report it).
- For a state: can every value be reached, and is every way out of it listed?
- A warning that no design points to a set: either the design is not written yet, or the
  set is not needed.

Tell the user where the files are, which keys, codes and meanings you proposed, which sets
wait for a decision, and where copies of a list differed.

## Language

The document is written in the language of `project.json` (`lang`). Keys and codes stay as
they are; names and meanings are in the document language. `keep_as_written` in
`project.json` lists names that stay in their own language (a product, a term of the
customer).

## When the customer has its own format

Some customers want this document in their own template. Before delivering, look at
`docs/formats/` (the index `docs/INDEX.md` lists the formats and the kinds of document each
applies to; this document is the kind `codes`).

- **A writing process applies**: write and confirm the source here as always, then make the
  customer's document by following that `process.md` step by step. Where it does not cover a
  case, do not improvise the format: settle it with the `adopt-company-format` skill, which
  adds it to the process, and then continue.
- **The customer has a format and no process exists yet**: run `adopt-company-format`
  first. It establishes the process once; this skill does not work a template out itself.
- **No company format**: the document rendered here is the deliverable.
