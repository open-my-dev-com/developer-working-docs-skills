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
stored), by the screens (what is shown and offered), by the APIs (what is exchanged) and by
the modules (what the steps compare and set).
When each document writes the list itself, they drift: the database has `PD`, the API says
`PAID`, one screen shows "Paid" and another "Payment complete", and a value added in one
place is missing in the others. So the list is written once, here, and every other design
points to it:

```json
{ "key": "status", "name": "Status", "type": "code", "code_set": "order_status" }
```

The renderers of the database, screen and API designs read the values from the set, refuse
a set or a code that does not exist, and refuse a list written in their own document. The
renderer of the module design refuses a set that does not exist and shows the codes of the
set beside the type of the value.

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
- Later, whenever a screen, an API or a module needs a list that no set holds yet.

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

**Read `references/set-file.md` before you write or change a set**: every field of a set and of a value with an
example, how a value that is no longer used is kept, and what changing a set that other designs already use
entails. The values are not yours to decide: each comes from a requirement, a decision or the user.

## 3. Point the other designs to the set

Replace any list written in another design by a pointer. The owning skill describes the
details; in short:

| Design | Pointer | What it gets from the set |
|---|---|---|
| Database (`write-database-design-html`) | attribute: `"type": "code", "code_set": "<key>"`, no `values` | stored values (or codes) with names, retired ones marked |
| Screen (`write-screen-design-html`) | item: `"code_set": "<key>"`; `values` only for the `tone` of a code; `options` only for choices outside the set, such as All | the word shown per code; the choices offered |
| API (`write-api-design-html`) | request or response item: `"code_set": "<key>"`; `enum` only to narrow to the codes this API uses | the codes |
| Module (`write-module-design-html`) | wherever a `type` stands (a module variable, a field of a data structure, an input, an output, a name made in a step): `"code_set": "<key>"` beside the `type` | the codes, shown under the type |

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
this document again after a database, screen, API or module design started or stopped
pointing to a set.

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
