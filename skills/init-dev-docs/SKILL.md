---
name: init-dev-docs
description: Sets a project up for the working documents, once, and for a project already under way first inspects what it has (agent instruction files, its own skills, rules, agents, hooks, plugins, templates, documents) so the user decides what is archived, removed, taken over or kept. Keeps the private folders out of git, records the language of the documents, puts the project facts into AGENTS.md or CLAUDE.md with the user's approval, surveys source code and existing material, and proposes which documents to make in which order. Use when the user wants to start using these document skills in a project, to tidy up, clean up, reorganize or replace a project's existing files, documents, rules or skills by these skills, says "init the docs", "set up the docs", "start documenting this project", asks how to bring an existing project in, or wants the documents brought up to an updated version of these skills. Run once per project; when run again it only reports the state. Does not write requirements or designs itself.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Setting a project up

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

This skill is run once, at the moment a project starts using the working documents. The
project may be new, or it may be half built with code, notes and files of its own. In both
cases the skill does three things and then hands over:

1. **Setup**: private folders kept out of git, the language, the project facts.
2. **Survey**: a list of what the project already holds.
3. **Plan**: a proposal of which documents to make, in which order. The user decides.

It creates no empty documents. A folder for requirements, architecture or anything else
appears when the skill that writes it has something to put there.

## Run it once

Start with:

```bash
python3 <skill-dir>/scripts/init.py status
```

`<skill-dir>` is the folder this file is in; run it from the project root.

- `not initialized`: go on with the steps below.
- `initialized on ... by ...`: the project is set up. **Do not go through the steps below
  again.** Tell the user when and by whom it was done and what the survey shows, pass on
  any `NOTE:` line (a private folder that git no longer ignores is worth fixing at once:
  running `setup` once more only restores the ignore rules and changes nothing else), and point to what comes next: the extraction
  of requirements (`extract-requirements`) when the survey still has items, or the skill for the document they want.
  To start over, the user deletes `docs/devdocs.json` themselves; do not delete it for them.

## 1. Setup

### Private folders

Three folders are never committed:

| Folder | Holds | Lives |
|---|---|---|
| `docs/local/` | A person's own files, such as material for a meeting | As long as they want |
| `.ai/tmp/` | Files a skill needs only while a job is under way, such as the survey | Until the job is done |
| `.ai/work-log/` | The work log of a person who chose to keep one: what was said in their sessions | The days they chose |

**Ask once whether a work log is kept.** A session can end without warning, and the next
one does not know what was said. A work log is every turn of the sessions in this project,
word for word, one file a day, kept on this computer and never committed, so that a later
session can look it up. It holds everything that is typed, so the person decides: ask them,
with two named answers, whether to keep one and for how many days (14 is usual, 0 keeps it
for good), and record the answer. The log takes up to 50 MB, the oldest days going first
when it is full; say so, and set another limit with `--mb` when they name one:

```bash
python3 <skill-dir>/../find-dev-docs/scripts/worklog.py set --keep yes --days 14
python3 <skill-dir>/../find-dev-docs/scripts/worklog.py set --keep no
```

The choice is each person's own and is kept beside the log, not in the settings the team
shares. Someone who joins later is asked at their first session.

Ask the user which language the documents are written in and who is setting the project
up, then:

```bash
python3 <skill-dir>/scripts/init.py setup --lang ko --by "Kim"
```

`--by` is the name of the person you are working for, as their colleagues know them. Take
the one git has for them (`git config user.name`) when there is one; otherwise ask them.
It is never a word for a role ("developer", "user") and never the name of a tool: the
setup refuses those. The name is also kept for this computer (`docs/local/person.json`,
not committed), and every entry made here is recorded under it, also after version control
is set up or changed. Each other person on the project is asked for theirs at their first
session.

In a git repository the command checks that git ignores both folders, adds the rules to
`.gitignore` when they are missing, and stops with `not set up` when git would still see
them. In a Subversion working copy it does the same with the property `svn:ignore` on
`docs/` and `.ai/`: those two folders have to be under version control for the property to
exist, so when they are not it stops and prints the command for the user to run (it does
not add folders to version control itself), and it also stops when a private folder is
itself versioned. Pass every `NOTE:` line on to the user: that `.gitignore` was changed and should be
committed, or that files under these folders are already tracked. When it stops, do not
work around it; tell the user what the message says.

It writes `docs/devdocs.json` (the language, and when and by whom the project was set up).
That file is committed: it is how everyone's tools know the project is set up.

### What the project already has

A project that is not new has its own ways: instructions the agent reads in every session,
skills, rules, hooks, templates, documents. Some do what these skills do, some act at the
same moment and say otherwise, some are only material to read. Set up on top of them, the
agent would get instructions from two sides and the same request could be answered by either.
So the first `setup` looks before it touches anything, and stops with `not set up` until the
user has decided about every finding.

```bash
python3 <skill-dir>/scripts/init.py inspect
```

It writes and changes nothing, so it can be run just to look. It lists what it found by name
and place, each with a number (`F-01`), a kind, and what can be done about it:

| Kind | What it is |
|---|---|
| `folder` | Files in a folder the skills write into (`docs/requirements/`, `docs/design/`, `docs/test/` and so on). A render would overwrite them, so they have to leave: archive or remove |
| `documents` | Documents elsewhere under a `docs/` folder, with a guess at their subject |
| `instructions` | `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` and the like |
| `rules`, `skills`, `agents` | The project's own, under `.claude/`, `.agents/`, `.codex/`, `.cursor/` |
| `hooks`, `plugins` | Hooks in the settings of the project and other plugins turned on for it |
| `support` | Other folders in the agent's folder (`.claude/hooks/`, `.claude/scripts/`, older copies): hook scripts and helpers the project's hooks, skills or instructions may call |
| `templates` | Issue and change request templates |
| `repository` | A repository inside this one (a multi-repository project). What is found inside it is listed too, and marked |

The script does not judge. **You do, by reading**: open what each finding holds, far enough to
say what it does. A skill named `intake` may take in requirements or parcels. Then tell the
user, in their words and briefly, grouped so that it can be decided in a few answers:

- what it is and what it does today,
- how it meets the skills: it **overlaps** (does what a skill does, or settles what a skill
  settles), it **interferes** (acts at the same moment, or tells the agent something a skill's
  steps contradict), or it is **material** (only read),
- what you propose, and what that means for their work tomorrow.

**Ask first which way of working leads.** An instruction file that tells the agent what to do in
every session (a skill to run at the start, a pipeline every request goes through, who may
write code) interferes by its nature, and so do the rules, skills and hooks it stands on. You
are reading it under its own instructions while you judge it, so do not settle the matter by
recommending that all of it is kept. Say plainly that the project has a way of working of its
own, name what it prescribes, and ask the user one question before the rest: do these skills
replace it, work under it for the documents only, or is that still open? The proposals for the
single findings follow from the answer. Where a rule of the project would stop the work (a
change needs an issue, a rule needs approval), tell the user so; it is theirs to waive.

What can be decided:

| Decision | Meaning | Who carries it out |
|---|---|---|
| `archive` | The files move, unchanged, to `docs/archive/` under their path. The default for what is no longer used | The script, with version control (`git mv`, `svn mv`) where the files are tracked |
| `remove` | The files are deleted | The script. **Only when the user asked for removal in so many words**; never your proposal for something the user has not read about. Tracked files can be brought back from the history; files version control does not track are kept until the user confirms again (`apply --untracked-too`) |
| `take-over` | It stays for now. The skill that writes a document on the same subject starts from it, and afterwards it can be archived or removed | The skills, later |
| `keep` | It stays as the project's own. The skills that would do the same are not used in this project | Nobody: it is recorded |
| `off` | It has to stop acting (a hook, another plugin) | **The user**, or you when the user tells you to. Say exactly what is to change and where. The script changes no settings, hooks or instructions |

```bash
python3 <skill-dir>/scripts/init.py decide F-03 F-04 --relation overlaps --as archive --note "replaced by the working rules"
python3 <skill-dir>/scripts/init.py decide F-08 --relation interferes --as off
python3 <skill-dir>/scripts/init.py split F-05                      # decide about its files one by one
python3 <skill-dir>/scripts/init.py setup --lang ko --by "Kim"      # carries out archive and remove, then sets up
```

- **A finding can be decided part by part.** When the user wants to keep some rules and archive
  the rest, or one skill of six, split the finding: `init.py split F-04` lists each file (each
  skill, for a skills folder) as a finding with a number of its own. Do not move single files
  by hand to get the same result: what you move yourself is in no record.
- **Hooks are turned off before their files move.** A hook whose script is gone fails at every
  prompt or at the end of every session. The listing says when hooks in a settings file call
  files of a finding, and `apply` leaves such a finding alone until the user has taken those
  hooks out of the settings. So the order is: the user edits the settings, then `init.py apply`.
- **Inspect first, then act.** Do not remove or move anything by hand before the inspection has
  run and the user has decided: what is gone before it was listed is in no record.
- **Settings are the user's.** The script never edits a settings file, a hook or an instruction
  file. Edit one yourself only when the user told you to clean it up, change only what they
  named, and report afterwards what you took out, key by key, so that they can check it in the
  diff. Permissions, and anything you are unsure belongs to the old way of working, you leave
  and name.
- **Another repository inside the project is read only from here.** Read its files; do not
  switch its branch, pull, stash or commit in it. To see what its main branch holds, use
  `git -C <folder> show <branch>:<path>`, which changes nothing. A switched branch restarts a
  running development server and can hide the user's work.
- **Do not edit `docs/devdocs.json` by hand.** To add what the user said later about a decided
  finding (where a removed document can still be read, for example), use
  `init.py note F-11 "text"`. It leaves the decision and what was done as they are.
- **Links.** After moving or removing, `apply` prints a `LINK:` line for each document left in
  the project that still names a file that is gone (a README pointing at a removed design, for
  example). Tell the user which ones; mend a link only where the new place is known.
- Something the inspection did not list, and that the user wants archived or removed too, is
  not yours to move quietly. Name it to the user, and move it only on their word, with version
  control (`git mv`), saying afterwards what you moved where.
- `decide` answers with the number and the place it recorded (`F-03 .claude/rules: overlaps,
  archive`). Read that line: it is the check that the number meant what you thought.
- Record only what the user said. A finding the user has not answered stays undecided, and the
  setup stays stopped; do not decide `keep` for the rest to get past it.
- Files inside another repository are not moved or removed from here: for them only
  `take-over` and `keep` can be decided. Clearing them is done by setting that repository up
  on its own.
- Files that version control is told to ignore (a person's notes, local settings) were kept out
  of the repository on purpose. The listing says how many a finding has. Archived, they go to
  `docs/local/archive/`, which is ignored too, not to `docs/archive/`, where they would show up
  as new files to commit. Tell the user where they went.
- Nothing is committed. The user reviews the moves and removals and commits them. Tell them
  that an archived skill, rule or instruction file stops being loaded once it has moved.
- The decisions are written to `docs/devdocs.json`, and the index of the documents hands them
  to every later session: what is kept (and which skills are therefore not used), what is to
  be taken over by which skill, what the user still has to turn off. `inspect` can be run
  again at any time; decisions are kept, new findings are added. Nothing is written to the
  project before the first `decide`. Later, when a skill's
  document carries what a taken-over file held, `decide` it as `archive` or `remove` and run
  `init.py apply`.
- `setup --archive` is the short way when the only findings are files in the skills' folders.

### Project facts

The other skills read facts about the project from `AGENTS.md` or `CLAUDE.md` instead of
asking for them each time: who is on the team and in which role, when the project starts,
who the parties are (the customer and its teams, other companies), which dates were
promised to whom.

1. Read what the project has. The facts go into `AGENTS.md`, whichever agent you are: Codex
   reads it, Claude Code reads it where there is no `CLAUDE.md`, and the blocks of the
   working rules and the coding rules go there too. A project without it gets one; do not
   create a `CLAUDE.md` or a `GEMINI.md`. A project that has a `CLAUDE.md` keeps it as it
   is and needs one line in it, `@AGENTS.md`, or Claude Code reads `CLAUDE.md` and leaves
   `AGENTS.md` unread; a project set up for Gemini CLI needs the same line in `GEMINI.md`.
   Facts that are already in `CLAUDE.md` stay there and are not repeated.
2. Note which of the facts are already there. Ask the user for the missing ones, a few at
   a time. A fact the user does not know yet is left out, not guessed; say that the skill
   that needs it will ask again.
3. **Show the user the exact text you would add, and add it only when they approve.** The
   file is theirs. Add one section, change nothing else in it, and do not repeat what the
   file already says.

```markdown
## Project facts

- Team: Kim (backend), Lee (frontend), both full time
- Start: 2027-01-11
- Parties: Customer: purchasing team (requests, acceptance); Customer: warehouse team (operations)
- Promised dates: phase 1 go-live 2027-04-01, asked for by the purchasing team on 2026-12-03
- Documents: Korean, under docs/
```

Write the heading and the labels in the language of the file. Keep out anything that
should not be read by everyone with access to the repository (pay, contract price).

## 2. Survey

**A new project with nothing in it yet needs no survey.** Say so and go on to the plan.

A project of any size is more than one agent can read attentively in one go: the later
files get skimmed, and nobody notices which ones. So the survey is counted and cut up by a
script, read in packages of a fixed size, and checked by the script again. You do not rely
on your own impression of having seen everything.

### List and measure

```bash
python3 <skill-dir>/scripts/init.py survey
python3 <skill-dir>/scripts/init.py work
```

`survey` lists every file of the project that is the project's own (what git tracks or
would track) and cuts it into items by folder; a folder too large to read in one go is cut
one level deeper. When the project has several repositories, the survey is still one,
kept with the documents: the repositories the working rules list with a `path` are taken
along, and `--also <folder>` adds one that is checked out here and not listed yet. Their
files appear under the way to them from this project (`../web/src/order.ts`), and that is
how a requirement names them later. A repository that is not checked out on this computer
is reported and left out; say so to the user, since nothing was read from it. It writes `.ai/tmp/survey/survey.json` and a checklist, `survey.md`.

Files a tool writes are counted and left out of the reading: dependency lock files
(`package-lock.json`, `poetry.lock` and the like) and code whose first lines say it was
generated (an API client made from a specification, for example). Nothing in them was decided
by a person; what they do is read from the files they were made from. The survey prints how
many it left out and where. Tell the user, so that a hand-written file caught by mistake is
noticed; `survey --with-generated` takes everything.

`work` prints the scale (items, files, lines) and cuts the looking into **packages**, each
small enough for one agent to read fully, with a task sheet per package under
`.ai/tmp/survey/work/` (`P01.md`, `P02.md`, ...). A sheet is complete in itself: what to
do, the exact list of files, and where to write the result.

Tell the user the scale and how many packages there are before going on. Reading a large
project with workers uses noticeably more of their usage allowance than a single pass;
let them say if they want to survey only part of it for now. In that case hand out only
the sheets of the items they chose; `collect` then reports the rest as not looked at, and
the survey keeps them for later.

### Read

- **One package**: read it yourself, following its sheet, and write its findings file.
- **Several packages**: give each sheet to a worker agent of its own, so that every package
  is read in a fresh context. Ask the tool for subagents explicitly ("run one subagent per
  sheet, four at a time"); tell each worker only: "Read `.ai/tmp/survey/work/P03.md` and do
  exactly what it says." Do not add to the sheet and do not summarise it. Do not read the
  packages yourself as well; your job is to hand out, collect and check.
- **Hand out a few at a time.** Start at most four workers together, and start the next ones
  as those finish. Twenty started at once can fail to start, or take all the memory of the
  user's computer, because some tools run every worker as a process of its own. A worker that
  failed to start has done nothing: start it again; its sheet is still there. If workers keep
  failing, go down to two at a time, or read the remaining packages yourself one after another.
  Where the tool offers both, start workers inside the session and not as processes of their
  own. When they do run as processes, look at the free memory of the computer before each
  round, start fewer when it is short, and end a worker's process when its findings file is
  written.
- **Before handing out, tell the user what it costs and let them choose**: how many workers,
  how many lines, and which model the workers run on. The model is the user's choice: name
  the one the workers would get, and use another only when the user says so. Do not pick a
  larger model for the workers than the session itself runs on.
- **The tool has no subagents**: take the packages one after another, writing each findings
  file before starting the next. If the session grows long, stop after a few packages and
  tell the user to continue in a new session; `collect` shows what is left.

A worker only describes: one line per file, a note per item. It does not decide what is a
requirement.

### Collect and check

```bash
python3 <skill-dir>/scripts/init.py collect
```

The command checks every findings file against its sheet: each file that was handed out
must be described or marked unreadable with a reason, and each item must have a note. A
package with a gap is not taken in; the command names the files that are missing. Hand
that sheet out again, to a new worker, and run `collect` again until it reports all
packages collected. Do not fill a gap by guessing from the file name.

What comes in: the note of each item in the survey, and the one-line description of every
file in `.ai/tmp/survey/files.json`, which the extraction uses later to find its way.

Then go through the result yourself:

- An item a worker suggested excluding stays `todo` until you have looked at the reason and
  the user agrees; excluding is done with `extract-requirements`.
- Files marked unreadable are listed in the survey. Tell the user which they are; they may
  be the most important material (a specification as a PDF, mock-ups).

**The survey is a working file, not a document.** It is not committed, it is not kept up
to date for its own sake, and it is deleted when everything in it has been dealt with.
What it leads to (requirements with the files they were read from) is what stays.

## 3. Plan

Tell the user what you found, briefly: how much there is of what, what is already
documented and how well, what cannot be read. Then propose an order. Requirements come
first, since every other document cites them:

- **Nothing built yet**: talk the requirements through (`discuss-requirements`) or write
  them from the material at hand (`write-requirements-spec-html`).
- **Material but no code** (a proposal, meeting notes, a specification from the customer):
  write the requirements from that material.
- **Code exists**: bring it in area by area with `extract-requirements`. Propose which area
  to start with, and why: the one the user is working on now, or the one best described by
  existing documents.

Say what you would leave for later and what you would leave out. The user decides the
order; write nothing further until they have.

Ask here, once: does the customer or the company have its own format for any of these
documents (a requirements template, a design template, a test sheet)? If so, the
`adopt-company-format` skill settles how to write in it before the first document of that
kind is delivered.

Say here, once, that how the team works (branches, commits, review, the issue tool, the
tools it talks in and what an agent may do there) is settled with the `define-working-rules`
skill, whenever the user wants; it is not part of this setup and nothing here waits for it.

**Say what the plugin can do for this project.** The user may not know which skills there
are. With the order, name the documents this project is likely to need and the ones it is
not, from what you found and with the reason (no screens, so no screen design; a library
that is not run as a service, so no operation scenario), and leave the choice to the user.
Point to `docs/README.md`: it lists every skill with a sentence to say and shows which
documents the project has so far.

## After the skills were updated

`docs/devdocs.json` records the version of the skills the documents were last brought up to,
and the setup writes it. When a newer version is installed, the session start says so:
that is the work of the `upgrade-dev-docs` skill, not of this one.

## What not to do

- Do not run the setup twice, and do not delete `docs/devdocs.json` or the survey.
- Do not create folders or files for documents that have no content yet.
- Do not change `AGENTS.md` or `CLAUDE.md` without showing the text and being told to.
- Do not write requirements, designs or a plan from this skill.
- Do not commit or push.
