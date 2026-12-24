---
name: extract-requirements
description: Brings a project that already exists into the requirements specification. Area by area, first settles what the business needs from the existing documents and the user (who does which work with it, what it is for, which rules it must keep), then reads the source code and records for each function which business requirement it serves, so that what is built without a known purpose and what is needed but not built both show. What is read from code is a finding, not an agreement, so it stays unreviewed until the user confirms it was meant, and what cannot be told becomes a question in the decision register. Works through the survey made by init-dev-docs. Use when the user wants to document a project that is already under way, turn existing code or documents into requirements, "reverse" requirements out of a codebase, or find what the documents do not cover yet. Not for a project with nothing built or written (discuss-requirements, write-requirements-spec-html).
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Requirements from an existing project

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

A project that is already under way has its requirements in three places: in the code, in
whatever was written down along the way, and in people's heads. This skill moves the first
two into the requirements specification and turns the third into questions.

It does not replace `write-requirements-spec-html`. That skill owns the format of a
requirement, the ids, the areas and the rendering; read it and follow it for everything
about how a requirement is written. This skill adds how to read an existing project and
how to keep track of what has been read.

## What code can and cannot tell you

Code says **what the system does**. It does not say why, who asked for it, or whether it
was meant. A limit of 3 attempts may be a rule the customer set, a guess by the developer,
or a leftover from a test. So:

- **What you read is a finding.** Write it as a requirement with status `unreviewed`. It
  moves on only when the user says it was meant, and then by the rules of the requirements
  skill (who agreed, on what basis).
- **Never invent the reason or the party.** `reason` comes from a document or from the
  user. When neither gives one, ask the user for that area; what they cannot say stays
  open.
- **When you cannot tell whether something was meant**, do not decide. Register a question
  (`track-decisions`): a magic number, a branch nothing reaches, code commented out, a
  TODO, a check that exists on one screen and not on its twin, a document and the code
  saying different things.
- **A document and the code disagree**: write neither as the requirement. Say both in the
  question and name the files.
- **A list of functions is not a requirements specification.** Functions are evidence for or
  against the business requirements; see the next section.

## Before you start

1. `docs/devdocs.json` must exist. If it does not, the project is not set up: use
   `init-dev-docs` first.
2. Look at the survey:

   ```bash
   python3 <skill-dir>/scripts/extract.py list
   ```

   `<skill-dir>` is the folder this file is in; run it from the project root. The list
   shows the items (folders and top-level documents) still to be looked at. If it says
   there is no survey on this machine (it is a private working file, so it does not travel
   with the repository), make one with `python3 <skill-dir>/../init-dev-docs/scripts/init.py survey` and then run
   `extract.py sync`, which marks what the requirements already cover.
   In a project with several repositories the one survey covers those that are checked out
   here (see `init-dev-docs`); their files are listed as `../<folder>/...`, and a requirement
   names them the same way. A repository that was reported as not checked out has not been
   read: do not write requirements for what it might contain.
3. Read the existing requirements, if there are any, and the waiting items of the decision
   register.

## The business comes first, the code second

What matters most in a requirements specification is what the business needs: who does
which work with this part of the system, what it is for, which rules of the business it has
to keep. None of that is in the code. Code gives a list of functions, fields and checks, and
a specification made only from it is an inventory of the software, not a statement of what
the customer needs. Left to itself, extraction produces exactly that inventory, because the
code is what is there to read.

So the order is fixed: **first the business requirements of the area, from documents and
from the user; then the code, to see which of them are built and what else is there.** The
business requirements are the frame; for every function read from code it is recorded which
of them it serves, or that its purpose is not known.

## One area at a time

Do not read the whole project in one go; what comes out is shallow and cannot be checked.
Agree with the user which area to take (members, orders, billing), pick the survey items
that belong to it, and finish that area before starting the next.

| Step | What is done | Done when | Read first |
|---|---|---|---|
| 1. What the area is for | The business requirements of the area, from documents and from the user | The user has said what the area is for, or it is asked | `references/reading.md` |
| 2. Read the code | What the system does that someone could observe | The places where behaviour is decided were read, the plumbing skipped | `references/reading.md` |
| 3. Write the candidates | Each candidate with the business requirement it serves | No candidate stands without one, or it is marked as having none | `references/candidates.md` |
| 4. Go through them with the user | The business requirements first, then what the code does | The user has spoken to each; nothing read from code is marked agreed without them | `references/review.md` |
| 5. Write, render, mark | The requirement files, the page, and the area as done | The render passes and the area is marked | `references/writing.md` |

**Read the file of a step when you reach the step, for every area**: also when the conversation was summarized and
the file is no longer in front of you. Do not work a step from what you remember of its file.


## When the survey is done

```bash
python3 <skill-dir>/scripts/extract.py finish
```

When nothing is left to look at and nothing waits, tell the user that the project has been
brought in and that the survey can go. It is a working file: everything worth keeping is
by now in the requirements (which name their files), in the register, and in
`not_a_source`. Delete it only when they agree:

```bash
python3 <skill-dir>/scripts/extract.py finish --delete
```

## Later: what the documents do not cover

The project keeps changing after it has been brought in. No survey is needed to see what
was added since:

```bash
python3 <skill-dir>/scripts/extract.py uncovered
```

It lists, by folder, the files that no requirement names and that `not_a_source` does not
exclude. A new folder there is either a new area to bring in, a change to an existing
requirement (add the file to its `built.refs`), or something to exclude.

## What not to do

- Do not mark a requirement read from code as agreed, and do not write a reason nobody gave.
- Do not settle a disagreement between a document and the code yourself.
- Do not describe classes, tables or endpoints as requirements. A design that exists is
  recorded by the design skills, afterwards.
- Do not change the code, and do not "fix" what looks wrong in it.
- Do not delete the survey without the user's agreement, and do not commit it.
- Do not commit or push.
