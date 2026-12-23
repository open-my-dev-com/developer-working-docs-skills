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
every rendered page except mock-ups, under the title the page has. After a document was
rendered for the first time, run `index` so that it appears there, and give the user
`docs/index.html` as the place to open. A file of that name that this skill did not write is
left alone.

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

A session can end without warning, and the next one knows nothing of what was said. When
the person working here chose to keep a work log, a hook of the coding tool appends every
turn of their sessions, word for word, to one file a day under `.ai/work-log/`. Nobody
opens or closes it, and it is never committed. The session start tells you whether one is
kept, or that the person was not asked yet (then ask once, and record the answer).

```bash
python3 <skill-dir>/scripts/worklog.py set --keep yes --days 14    # 0 keeps it for good
python3 <skill-dir>/scripts/worklog.py set --keep yes --mb 200     # the room the whole log may take; 50 MB unless named, 0 for no limit
python3 <skill-dir>/scripts/worklog.py set --keep no
python3 <skill-dir>/scripts/worklog.py status
python3 <skill-dir>/scripts/worklog.py show --grep refund          # the turns that hold a word, with the turn before and after
python3 <skill-dir>/scripts/worklog.py show --day 2026-12-18 --last 10
```

- **Look there when you lack what was said**: the user speaks of something from an earlier
  session, or a job was cut off and its plan does not tell enough. Search by a word or read
  the end of a day; do not read whole days without a reason.
- **It is an aid to memory, not a record of the project.** What was decided lives in the
  requirements and the decision register. When the log shows something the user decided
  that is in neither, write it there now, with the conversation of that day as its source,
  and tell the user.
- **It is private.** It holds everything that was typed. No document names it as a source,
  and nothing is copied from it into a file that is committed. Each person chooses for
  themselves whether to keep one, for how many days and how much room it may take. When a
  session starts, days older than that are removed, and then the oldest days while the log
  takes more room than its limit; the file of today always stays. Change the choice whenever the user asks, and remove days that
  are there only with their word.
- Where the coding tool runs no hooks, no log is written; say so when the user asks for
  one there.

`docs/INDEX.md` says where each kind of document is, which files are the source and which
are generated, how to read the ids, the requirement areas with their counts, and the current
state (requirements by status, open questions and who they wait on, the latest discussion).

It is generated from the documents. Never edit it. Create or refresh it with:

```bash
python3 <skill-dir>/scripts/devdocs.py index
```

Run from the project root; `<skill-dir>` is the folder this file is in. When the tool's hooks
are active, the index is refreshed and handed to you at the start of every session, together
with the full lookup command, so you may already have it in context. If you do not, read
`docs/INDEX.md`; if the file does not exist, run `index` once to create it and tell the user
that you did.

Refresh the index after documents were added or changed in this session, so the next session
starts from the right picture.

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

Every design document, the plan and the decision register name the requirements they rest
on. When a requirement changes, those places may no longer be right, and nobody remembers
all of them.

```bash
python3 <skill-dir>/scripts/devdocs.py impact REQ-ORD-001
python3 <skill-dir>/scripts/devdocs.py impact DEC-011
python3 <skill-dir>/scripts/devdocs.py stale
python3 <skill-dir>/scripts/devdocs.py untested
```

- `impact` lists everything that names a requirement: process steps, screens, APIs, architecture parts,
  entities and attributes, resources of the environment design, operation scenarios, plan tasks, test specifications, other requirements, and items of
  the decision register. For each place it says whether the document is a draft
  or was confirmed, and whether it was confirmed **before** the requirement's last change.
- `stale` lists, for the whole project, the places in confirmed documents that name a
  requirement which has changed since, or was retired.
- `impact DEC-011` does the same for an item of the decision register: whether it still
  holds (or was replaced, rejected or withdrawn, and by which item), and every file under
  `docs/` that names it, apart from mentions in a history. `stale` also lists every place
  that names, as a basis, an item that no longer holds; each document's own renderer
  refuses those too. Test specifications are free text and are not searched for this.

- `stale` also lists the confirmed database, screen and API designs that point to a code
  set which is not what it was when they were confirmed, with what is different (a value
  added or removed, a name or stored value changed, a value retired, other allowed
  changes). Such a design still renders, with the new values, but nobody decided what the
  screen shows for the new value or what the API does with it. `seen` records what each
  code set held, together with the requirements, so run it when a design is confirmed and
  again after it was looked at.
- `untested` lists the requirements that no integration, system or acceptance test case
  names (under `verifies`, or under `covers` in an acceptance case), with the count per
  level, and the cases that name a requirement which is gone. A requirement in the list is
  not necessarily a gap (it may be checked by a unit test or a review):
  go through it with the user and do not write cases to empty the list.

Use `impact` when the user is about to change a requirement ("what would this affect?"),
and right after one changed. Use `stale` when asked whether the documents are up to date;
the index at session start gives the count.

What it tells you and what it does not:

- **Confirmed before the change**: someone has to look at that place again. It may need a
  change, or it may still be right. Listing is not the end of it: offer to carry the change
  through now, document by document, with the skill that owns each (each has a section
  "When a requirement changed"). When a document is confirmed again its date moves on and
  the place drops off the list. Do not edit a document from this skill, and do not clear
  the list by touching dates.
- **Code**: when the requirement says where it is built, those files are listed, and whether
  the code was last looked at before the change. (`extract-requirements` records this for
  an existing project, `finish-implementation` at the end of new work.) Changing the code is the developer's work;
  the test specifications are then brought up to date from the changed code with the test
  skills. A test specification is therefore reached through the code, not listed by
  requirement, unless it happens to name the id.
- **In progress**: the document is still being written; point its author to the change.
- **Waiting register items**: a question or proposal about this requirement is open. The
  change may answer it or make it pointless; say so.
- **Which came first** is decided exactly when the document recorded, at its confirmation,
  how many changes each of its requirements had had (`devdocs.py seen <document>`, run by
  the skill that confirms it). A document without that record is compared by date, and a
  change on the very day of the confirmation is listed as one to look at, marked "order
  not recorded": better looked at once too often than missed.
- It follows ids, not meaning. A place that depends on a requirement without naming it is
  not found.

## Ids in a page are links

After each render the index turns every id of another item in the pages of the documents
into a link to the place of that id (a page you keep elsewhere under `docs/` and the
meetings are left alone): a requirement named as the basis of a module leads to
the requirement, with its reason, where it came from and its history, and from there to the
decision it rests on. Nothing has to be written for it, and a page opened as a file works
the same as one served. An id is linked only when its place exists (the page of that item,
or the item in the page of its document), so an id of a document that is not written yet
stays text. The Markdown copies are not linked.

When a user asks where a requirement or a decision came from, the same path answers it:
`devdocs.py impact <id>` for what names it, and the item itself for its sources.

## When the numbers of a kind of id run out

An id ends in a number with leading zeros (`REQ-ORD-001`, `DEC-014`), and the ids of one
kind have one width. There is no largest number. When the next id no longer fits (after
999 with three digits), the skill that gives out ids stops and names this command instead
of handing out `1000` next to `999`:

```bash
python3 <skill-dir>/scripts/ids.py check              # the width of each kind, and what is due
python3 <skill-dir>/scripts/ids.py widen REQ          # what would change; nothing is written
python3 <skill-dir>/scripts/ids.py widen REQ --write  # every REQ id gets one more digit: 001 becomes 0001
```

1. Tell the user that the kind is full and what widening does. Run it without `--write` and
   show them the list: the files renamed, the places rewritten, and the files outside the
   documents (code, tests) that name an id in the old width.
2. With their word, run it with `--write`. Every `.json`, `.md` and `.html` under `docs/`
   is rewritten, the rules file and the plans too; a copy of each file as it was is kept
   under `.ai/tmp/ids/`. `docs/local/` and `docs/meetings/` are left as they are: they
   record what was said at the time.
3. Files outside the documents are never changed by the command. Ask the user whether the
   ids in the code are to be changed as well, and change them only on their word.
4. Render the documents again with their skills, then ask for the id again: the count goes
   on at `1000`. The commit is the user's.

Commit messages and tickets keep the old form. `devdocs.py impact REQ-ORD-001` still finds
the requirement and says how it is written now. An id is never made shorter. A kind the
check reports with two widths is brought to the wider one with the command it names.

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
- Do not edit `docs/INDEX.md` or `docs/index.html` by hand.
- Do not read whole generated files to answer a question the lookup can answer.
