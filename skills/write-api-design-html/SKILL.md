---
name: write-api-design-html
description: Writes the API design of a system together with the user, under docs/design/api/. One document per API, complete enough to build from. Each has how it is called (method and path over HTTP, or the name of a message, procedure, function or command), who may call it, the request (headers, path variables, query, body, a real example), the responses (success body, every error with status, code and message, examples), the processing as a flow diagram followed by the detail of each step (checks, database access with its condition, columns, values and expected rows, transactions, external calls with time limit and retry), what is logged and how to search it. Common rules are written once. Renders a list, HTML, Markdown and an OpenAPI file. Use for an API design or specification, endpoint design, messages or calls between programs, request and response definitions, backend processing design, error codes, or when a screen needs an API that is not designed yet. Use after screens and tables exist.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# API design

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

The API design says, for each API of the system, what it receives, how it processes it and
what it returns, precisely enough that somebody builds it without asking. Two people read
it: the one who builds the API, and the one who builds the screen that calls it.

A list of fields is not a design. A design also says in which order things are done, where
the flow ends early and with which answer, which rows are read by which condition, what is
written in which transaction, what happens when an outside system does not answer, and what
is logged so that it can be found later.

## What counts as an API here

Anything one program calls in another and gets an answer from: an HTTP endpoint, a message
over a socket, a remote procedure, a function of a library that others build on, a command.
They have the same parts (what goes in, what comes back, what can fail, what is done in
which order), and this document is written the same way for all of them. Two things differ:

- **How it is called.** Over HTTP: `method` and `path`. Otherwise: `"transport"` (one
  lower-case word: `grpc`, `socket`, `function`, `command`, or the project's own) and
  `"call"`, the name the caller writes. `"transport"` in `common.json` sets it for every
  API of the project; an API can still give its own.
- **How an outcome is named.** Over HTTP `status` is the number. Otherwise it is the name
  or number that transport uses (`OK`, `NOT_FOUND`, an exit code). Use the same names in
  `responses`, in the exits of the flow, and in the errors.

Headers, path variables and query belong to HTTP and are left out elsewhere; what is
passed goes into `request.body.items`. The OpenAPI file holds the HTTP APIs only. An
external call that is not HTTP gives `"call": { "name": ..., "via": ... }` in place of
`method` and `path`.

## Five rules

1. **The user decides which APIs exist.** Suggest from the screen design (`--suggest`), as
   questions. An API you only thought of is a candidate until the user takes it up.
2. **One API at a time, with the user.** Write a draft through questions, show it, correct
   it, and have the user confirm it. Do not write ten APIs ahead of the conversation.
3. **The flow comes first; the details follow from it.** Write the steps in order and where
   each can end. Then say, for each step, exactly what it does. An error that no step
   returns, or a step whose failure has no answer, is a hole.
4. **Every value is named.** A database access gives its condition, its columns, the value
   written to each, and how many rows are expected and what is done otherwise. An external
   call gives its time limit and its retry. A log gives its event name and its fields.
5. **Nothing from memory about the outside.** A field, a limit or a rule of an external
   system comes from its document or its answer; say which. What nobody has said is a
   decision in the register.

## What it rests on

- **The screen design** (`docs/design/screens/`): an API names the screen and the action
  that call it. Messages shown on an error are the messages of the screen design.
- **The database design** (`docs/design/database/`): tables and columns are named as they
  are there. A table or a column the API needs and the database design lacks is a finding:
  tell the user, and do not confirm the API before the database design has it.
- **The code definitions** (`docs/design/codes/`): a request or response item whose value
  is one of a closed list points to its code set with `code_set` and the renderer fills the
  codes in. The list is not written again here.
- **The environment design** and **the operation scenarios**, when they exist: the
  environments of an external dependency; `S-06` in a text becomes a link.
- **The requirements** and **the decision register**.

None is required to start. What is missing is not checked.

## Order of work

1. **Common rules** (`common.json`), once, before the first API: base path, names, value
   formats, authentication, the headers of every request and response, the error format
   and the errors any API can return, the log format and its common fields. Ask; recommend
   where you have a reason. See `references/questions.md`.
2. **Which APIs.** `--suggest` lists the actions of the screen design that do something
   and that no API is called from. Offer them one at a time, or a few of one kind together
   when the same answer plainly fits them all. For each the user says:
   write it now, keep it as a candidate, or no API is needed (`skipped` in `project.json`).
3. **One API**: basics, request, responses, then the flow, then each step. The part "One
   API" of `references/questions.md` lists what to ask. Show the
   rendered document. The user confirms.
4. **External dependencies** (`externals.json`) when the first API calls one.

## What nobody has answered yet

Do not invent an answer, and do not write a placeholder such as "to be decided".

1. Register the question with `track-decisions` (a file under
   `docs/decisions/source/waiting/`, with `raised.doc` `api` and `raised.where` naming
   the API and the place).
2. Put `"decisions": ["DEC-043"]` on the thing the question is about: the API, `auth`,
   `request`, `responses`, one item of the request or the response, one error, one step,
   one entry of `db`, one log. The document shows the question at that place.
3. Leave the undecided value out: no `enum` yet, no `message` yet, no `rows` case yet. An
   item that waits for a decision may be left out of the example.
4. An API with a question that waits cannot be confirmed; `--todo` lists it.

When the user is not there to answer (they left answers beforehand, or the session runs
unattended): write what was answered, register the rest as above, render, and stop
before confirmation. Tell the user the open questions first when they return.

## The states of an API

| `status` | Meaning | What it needs |
|---|---|---|
| `candidate` | Raised, not taken up yet | A title; `raised` (by, on, why) helps |
| `draft` | Being written | Anything; the document lists what is still missing |
| `confirmed` | The user confirmed it | Everything below, `confirmed_by`, `confirmed_on`, and no open decision |

Only the user confirms. `--todo` lists what each draft still lacks.

## The source

`docs/design/api/source/`. Only the source is edited.

**Before you write or change a file of the source, read `references/source.md`.** It says what every field of
each file holds and what the renderer refuses, with an example of each: `project.json`, `common.json`, `externals.json`, `apis/API-ORD-021.json`.
Do not write a field from memory of an earlier project or of this conversation: after a long session the
details are no longer in front of you, and that file is where they are.

## History

Each API keeps its own `history`; `project.json` keeps that of the common parts. The list
shows all of them together, so nothing is written twice.

```json
"history": [
  { "date": "2026-12-09", "by": "Kim", "kind": "new", "changes": ["First version."] },
  { "date": "2026-12-10", "by": "Kim", "kind": "change", "changes": [
      "Step 6: refuses after one hour from payment; error `CANCEL_PERIOD_OVER` added.",
      "Step 8: attempts reduced from 3 to 2." ] } ]
```

- `kind` is `new` or `change`. `changes` lists what changed, one thing per entry, naming
  the step, the item or the error: a reader of the old version must find what to redo.
- The first entry gives "written by" in the document, the last one "last changed by".
  `confirmed_by` and `confirmed_on` say who confirmed the API as final, and when: that is
  the user, not the writer.
- What another design still needs (a column, a screen message) is not written into this
  design, neither as history nor as a note. The renderer reports a missing table or
  column itself; anything else is told to the user in the conversation.
- In the document the history is folded and stands above the basics, newest first.

## Render

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/api              # the list, the common rules and one document per written API
python3 <skill-dir>/scripts/render_spec.py docs/design/api --check      # validate only
python3 <skill-dir>/scripts/render_spec.py docs/design/api --suggest    # actions of the screen design no API is called from yet
python3 <skill-dir>/scripts/render_spec.py docs/design/api --todo       # what each draft still lacks
python3 <skill-dir>/scripts/render_spec.py docs/design/api --openapi    # also write openapi.json
python3 <skill-dir>/scripts/render_spec.py docs/design/api --next-id ORD
```

Python 3, standard library only. It writes:

- `api.html`, `api.md`: the API list by group with states, the common rules, the external
  dependencies, open decisions and what has not been talked about.
- `detail/API-ORD-021/API-ORD-021.html`, `.md`: one self-contained document per draft or
  confirmed API. The HTML draws the flow; the Markdown carries it as a Mermaid diagram and
  as a table.
- `openapi.json` with `--openapi`: an OpenAPI 3.1 description of the drafts and the
  confirmed APIs, made from the same source. The design is the source; the file is
  generated and never edited. Validate it with the project's own OpenAPI tool before it is
  given to anybody.

It refuses a confirmed API that lacks something, a maximum response time the external
calls can exceed, an example that does not match the items,
a path variable that is not described, an exit to an error the API does not have, a pointer
to a screen, a step or an external dependency that does not exist, a secret written out,
and a paragraph over 300 characters.

## Written to be read

- The HTML is designed to be read on a screen: the endpoint and the purpose at the top,
  key facts as cards, a flow diagram, step cards. It is not the Markdown with borders;
  do not judge a source by how it would read as plain text.
- One statement per entry; particulars one by one.
- Values are exact: the status, the code, the column, the number of seconds.
- Say a thing once. The retry of an external system is in `externals.json`; a step repeats
  it only where it differs.
- No sentence that would be true of any API.
- A cell is a fact, not a story: "Cancelled. An order already cancelled gets the same
  answer.", not an account of how it came about.
- An id of another document is never left alone. The renderer writes the name with the id
  in brackets, "Order detail (SCR-ORD-020)", for a screen, an API, a requirement or a
  register item, in running text as well. Write only the id in the source.

## When something changes

- **An API gains an answer** (a new error code, a new value of an item): the screens
  that call it must say what they do for it. Render the screen design; it lists the
  calls that no longer cover every answer.
- **A screen changes**: `--suggest` lists new actions. An API whose caller changed goes
  back to `draft`, is changed with the user, and is confirmed again.
- **A table changes**: the renderer reports columns that no longer exist.
- **A requirement changes**: find where it is met (`devdocs.py impact REQ-...` of
  `find-dev-docs`), then as above.
- **Whenever an API is confirmed**, the first time too, run `devdocs.py seen api` when
  `find-dev-docs` is available: it records which state of each requirement the APIs were
  confirmed against, so that a later change of a requirement shows up.
- **After it is built**: when the code had to differ from the design, change the design
  with the user; do not leave the two apart.

Record changes in `history`.

## When the customer has its own format

Write the APIs first; they stay the source. Then follow `adopt-company-format` (kind
`api`). An API list and an item sheet per API in a spreadsheet are the common case.

## Language

Write the source in the language the user works in. Labels exist for `en`, `ko`, `ja`.
Paths, item names, codes, events, table and column names stay as they are.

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

Before the user confirms a design, have it read by someone who has to build from it and
did not write it: what blocks them, what they would have to guess, where two documents
disagree. In Claude Code the plugin brings this reader as the agent
`dev-docs:build-reviewer`; elsewhere start a separate agent with that task. Settle what it
reports with the user before the status becomes `confirmed`.

## What not to do

- Do not decide for the user which APIs exist, and do not write APIs to cover every screen.
- Do not confirm an API yourself.
- Do not write a step without saying what happens when it fails.
- Do not write an external call without its request, its success test and what is done
  for each result.
- Do not write a database access without its condition and what is done for each row
  count that can occur. Do not list cases that cannot occur.
- Do not leave anything to be guessed that the design can state. What truly cannot be
  known yet is a decision in the register, not a gap in the document.
- Do not invent a table, a column, a screen message or a rule of an external system. What
  is missing in another design is a finding for that design.
- Do not invent a time limit, a retry or a limit. Recommend one with your reason and let
  the user decide, or register a decision.
- Do not write a secret, a real token, or real personal data in an example.
- Do not edit the generated OpenAPI file.
- Do not commit or push; that is the user's.
