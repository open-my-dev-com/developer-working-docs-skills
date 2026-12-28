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

Three folders are never committed. Read `references/private-folders.md` at the setup: what each holds, where it
lives, and how it is kept out of version control.

### What the project already has

A project that is not new has its own ways: instructions the agent reads in every session, skills, rules,
documents. **Read `references/existing-project.md` before you set such a project up**; it says what to look for,
what is kept as it is, what is asked, and what is never overwritten. A new, empty project skips it.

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

### The name of the project

The page that lists the documents (`docs/index.html`) carries the name of the project at its
head. Ask the user what the project is called and record the answer, once the setup has
written `docs/devdocs.json`:

```bash
python3 <find-dev-docs skill dir>/scripts/devdocs.py project --set "NAME"
```

Do not take the name of the folder or of the repository, and do not take one from a file
without asking: either may be a working title. A user who has no name yet leaves it open;
the head then names no project, and the session start asks again.

## 2. Survey

**A new project with nothing in it yet needs no survey.** Say so and go on to the plan.

A project of any size is more than one agent can read attentively in one go: the later
files get skimmed, and nobody notices which ones. So the survey is counted and cut up by a
script, read in packages of a fixed size, and checked by the script again. You do not rely
on your own impression of having seen everything.

Read `references/survey.md` before you survey: how the project is listed and measured (`init.py survey`,
`init.py work`), how each package is read and its findings written, and how the findings are collected and
checked (`init.py collect`). The survey is done when the check passes.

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
