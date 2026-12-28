---
name: find-dev-docs
description: Finds things in the working documents under docs/ (requirements, the register of decisions needed, business processes, the system architecture, the project plan, the common UI design, screens, the database design, AI discussion records and transcripts, meeting notes, unit and integration test specifications) quickly and cheaply, and keeps docs/INDEX.md, the index of those documents. Use before answering any question about what is required, what was decided, why, who is waiting on whom, or where a document is, for example "what was the requirement for address changes?", "why did we decide that?", "which test covers the order cancellation?", and before starting work that depends on a requirement. Also use to set up or refresh the index ("index the docs", "update the document map"). Not for writing or changing the documents themselves. Also shows what a change to a requirement touches (impact) and which confirmed documents name a requirement that changed afterwards (stale).
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Finding things in the working documents

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

The documents under `docs/` are written by other skills in fixed places with fixed ids. That
makes them quick to search, provided you look in the right files. Searching blindly does not:
the generated HTML of a requirements specification can be over a megabyte, and it is not the
source of truth.

This skill gives you two things: an **index**, `docs/INDEX.md`, and a **lookup command** that
answers in a few lines.

## The index

`index` also writes `docs/index.html`, the page a person opens to move between the rendered
documents: a list of them on the left, the chosen one on the right, and a second one beside it
when two are to be read together (requirements next to the decisions, for example). It lists
every rendered page except mock-ups. The main page of a document stands there under the name
of its kind (requirements specification, screen design), the same in every project, and not
under the title somebody gave it; a page inside a document (a screen, a test specification,
an API) stands under its number and name. After a document was rendered for the first time,
run `index` so that it appears there, and give the user `docs/index.html` as the place to
open. A file of that name that this skill did not write is left alone. In the list, the pages
of one document (its screens, the specifications of one kind of test) are one line that
opens on a click, and a box finds a page by its number or name.

The head of that list is the name of the project, and **the name is the user's to give**.
While none is recorded the head names no project, and the session start says so with the
wordings the documents carry in their titles.

```bash
python3 <skill-dir>/scripts/devdocs.py project                      # the name recorded, and what the documents carry
python3 <skill-dir>/scripts/devdocs.py project --set "Online shop"  # what the user answered
```

- Show the user the wordings and ask what the project is called. Record only what they
  answer. Do not pick the wording most documents carry, and do not take the name of the
  folder or of the repository: a name that looks obvious to you may be a working title.
- A document whose title carries another name is listed by `project`. Tell the user; the
  title may be meant as it is. Change one only on their word, in `title` of that document's
  `source/project.json`, and render the document again.

`index` also writes the list of the unit, integration and system test specifications,
`docs/test/<kind>/<kind>.html`: one row per specification with what it verifies, its number
of cases and its last change, read from the pages themselves. Do not write or edit it; it is
written again at every `index`, and it goes away when the last specification of its kind
does.

It also tells the session about a job an earlier session started and did not finish (see
"A job that may stop at any moment" in the index, and `devdocs.py work list`). The plans
are in `.ai/plans/`: `<name>.md` is the page for the user, `done/` holds the closed ones,
`journal.jsonl` what the renderers wrote. None of it is committed.

**The requirements for a design.** `devdocs.py requirements` prints the areas, the actors, the
glossary and every requirement in a line (id, status, title, kind, priority, waiting
decisions). `devdocs.py requirements ORD REQ-MEM-003` prints the requirements of those areas
and those ids exactly as their files hold them, without their history. Use it where a design
needs the requirements, in place of opening every file.

**Working files.** `devdocs.py tidy` says what lies under `.ai/tmp/`, whether each thing may
go and why; `devdocs.py tidy --delete` removes what is finished (an empty folder, the
working files of a job closed with every step done, the list of an upgrade that is
recorded). It never removes an answer of the user that was not applied, the list of an
upgrade or a survey with open work, or the working files of a job that is open or was ended
early; it says what each of those waits for. A folder no job names is removed only when it
is named (`tidy --delete <folder>`). The session start tells of what can go and of what was
not touched for two days.

It also writes `docs/README.md` once, for the people of the project: how to read the
documents, how to answer the decision register on the page, and what they can ask for,
one line for each skill with a sentence to say and whether that document is in the project
yet. English, Korean and Japanese are written as they are; for another language the file is
in English and you translate it. What a person wrote in a `docs/README.md` is never
touched: only the part between the two marks (`dev-docs:ask`) is written again when a
document was added, so notes go outside it. A README from an earlier version has no such
part: it gets one at its end when nobody changed the file. When somebody did, it is left
alone; `devdocs.py readme` says so, and with the user's word `devdocs.py readme --add`
puts the part at its end.

## Whose name an entry carries

Every entry you write names a person (`by`, `author`, `confirmed_by`): the one you work
for in this session. The session start tells you the name.

```bash
python3 <skill-dir>/scripts/devdocs.py who                 # the name in use, and entries that hold a role or a tool
python3 <skill-dir>/scripts/devdocs.py who --set "Kim"     # the name of the person at this computer
python3 <skill-dir>/scripts/devdocs.py who --fix           # put the name where a role or a tool stands
```

- The name is the one the person gave for the computer they work on
  (`docs/local/person.json`, not committed), else the one git has. A name given here stays
  when version control is set up or changed later, so the entries of one person do not
  carry two names.
- When neither is known, ask once and record the answer with `--set`. Never write a word
  for a role ("developer", "user") or the name of a tool: they say nothing about whose work
  an entry is, and `--set` refuses them. Do not take the name of whoever set the project up
  for the person working here.
- `--fix` changes entries only where a role or a tool stands, and only with the user's word
  that those entries are theirs: on a team they may be someone else's.

## The work log

A session can end without warning, and the next one knows nothing of what was said. A project can keep every turn of
its sessions in files that are never committed. Read `references/work-log.md` when the user asks about it, when you
have to find what an earlier session said, or before you turn it on or off: the choice is the user's, and the file
says what is kept, for how long, and how it is looked up.

## Looking something up

```bash
python3 <skill-dir>/scripts/devdocs.py find address change
python3 <skill-dir>/scripts/devdocs.py find REQ-ORD
python3 <skill-dir>/scripts/devdocs.py find refund --kind decision
```

Every word must match; matching ignores case and works on parts of words, in any language.

For "what was decided about X", search without `--kind` first. A settled item of the
decision register (`DEC-...`) is `--kind needed`. `--kind decision` is a decision written
in meeting notes, or in a discussion record of an earlier version of the skills
(`docs/meetings/ai/`); those records are no longer written, and the ones there stay valid.
Each result is one line: kind, id, state when it matters, title, path.

```text
requirement REQ-ORD-002       [reviewing] Change the delivery address of an order  docs/requirements/source/order(ORD)/REQ-ORD-002.json
needed      DEC-014           [approved] Until when the delivery address can be changed  docs/decisions/source/settled/2026-12/DEC-014.json
integration IT-ORDR-01        Payment succeeds  docs/test/integration/IT-ORDR/md-case/IT-ORDR-01.md
```

| Option | Use |
|---|---|
| `--kind` | Only one kind: `requirement`, `needed` (the decision register: proposals and questions), `process`, `component`, `code` (a code set of the code definitions), `rule` and `tool` (the working rules and the tools of the team), `task` (the project plan), `screen`, `api`, `resource` (the environment design), `scenario` (operation), `ui` (the common UI design), `entity`, `decision`, `open`, `proposal`, `discussion`, `unit`, `integration`, `system`, `acceptance`, `meeting`, `said` |
| `--transcripts` | Also search the transcripts an earlier version of the skills kept of discussions (kind `said`). Off by default. For what was said in the sessions of this project, see the work log below |
| `--limit N` | Print at most N results (default 20) |

How to search well:

- Start with one or two distinctive words. Add a word to narrow down, not a sentence.
- Search in the language the documents are written in. If nothing matches, try the other
  likely word for the same thing, or the id prefix of the area (`REQ-ORD`).
- A result names a file; open that file, and only that file, to read the detail. Do not open
  `requirements.html`, `requirements.md` or anything under `docs/requirements/md/`.

## What a change touches

Every design document, the plan and the decision register name the requirements they rest on. When a requirement or
a decision changes, is retired or is about to change, read `references/change.md`: `devdocs.py impact <id>` and
`devdocs.py stale` list what names it, and the file says how to read the lists and what to tell the user. Nothing
is changed from this skill. `devdocs.py untested`, described in the same file, lists what no test names: the
requirements no test case names, and the modules and operations of the module design no unit test specification names.

## Ids

An id of another item is a link in the pages of the documents, and the numbers of a kind of id have no largest
value. Read `references/ids.md` when the user asks how the links come about, and **before you do anything when a
skill says that the ids of a kind are full** (`ids.py widen`): every id of the kind is widened together, only on
the user's word.

## Answering from what you find

- **Cite the id and the file.** "REQ-ORD-002 (unreviewed)", "decision D2 of 2026-12-07",
  "DEC-004 (waiting on the warehouse team)".
- **Say the state.** A requirement that is `unreviewed` or `reviewing` is not agreed. One that
  is `retired` no longer applies. A register item that is `waiting` is a question or a
  proposal, not an answer.
  Never present any of these as what is settled.
- **For "why"**, follow the chain: the requirement's `history` says what each change was
  based on, and the item of the decision register says who decided, when and why. Where a
  change rests on a meeting, that points to the meeting notes.
- **When nothing is found, say so.** Do not fill the gap from the code or from what seems
  reasonable. That something is not written down is itself the answer, and often the reason
  to hold a requirements discussion.
- **Requirements and tests are linked through the code.** A test specification is written
  from the code and does not name the requirement it verifies. To find the tests of a
  requirement, take the files it is built in (`impact` lists them) and look for the test
  specifications of those; when the requirement does not say where it is built, search by
  words and say that the list may be incomplete.

## What not to do

- Do not edit any document from this skill. Changes go through the skill that owns the
  document.
- Do not edit `docs/INDEX.md`, `docs/index.html` or a list `docs/test/<kind>/<kind>.html` by hand.
- Do not read whole generated files to answer a question the lookup can answer.
