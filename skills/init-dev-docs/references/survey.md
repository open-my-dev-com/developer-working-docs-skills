# Step 2: the survey

How what exists is listed and measured, read package by package, and collected and checked. Read it before the survey of a project that has something in it.

## List and measure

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

## Read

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

## Collect and check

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
