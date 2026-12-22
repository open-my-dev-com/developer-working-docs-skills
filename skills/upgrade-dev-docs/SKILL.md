---
name: upgrade-dev-docs
description: After these document skills were updated to a newer version, goes through what the new version asks of a project that already has documents, and carries it out. Reads the notes of every version in between and checks each document with the installed version, turns the result into a list of work, does each piece with the user (what was left thin under the older rules, such as questions without their background, entries under the wrong name, requirements without the business need behind them), then renders every document again and records the version. Use when the session start says the skills were updated, or when the user says "the plugin was updated", "bring the documents up to the new version", "apply the changelog to this project", "upgrade the docs", or asks what changed in the skills and what it means for their documents. Not for setting a project up the first time (init-dev-docs).
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, no packages to install.
---

# Bringing a project up to a newer version of the skills

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop.

The skills change. A rule is added (a question has to say why it is a question), a way of
working is turned around (business requirements before functions), a page gets a new part.
Documents a project already has were written under the older rules, and they do not change
by themselves: rendering them again gives the new look, but what the older rules never asked
for is still missing from them. This skill finds that and has it done.

`docs/devdocs.json` records the version the documents were last brought up to. When a newer
one is installed, the session start says so. Tell the user before other work, and go on with
their word; it can also wait for a better moment, and the user says when.

## 1. Look

```bash
python3 <skill-dir>/scripts/upgrade.py look
```

It changes nothing in the documents. It prints the two versions and a list of work, `U-01`,
`U-02`, ...:

- one piece for every note of the versions in between (`references/upgrade-notes.md`): what
  changed, how to find what it concerns in this project, what to do,
- one piece for every document that no longer passes the check of the installed version, or
  passes with remarks.

The list is kept in `.ai/tmp/upgrade/work.json`, which is never committed, so the work can
stretch over several sessions; `look` can be run again and keeps what was settled.

**What the user decided at an earlier upgrade is not asked again.** A remark of a check
that the user left as it is ("keep it like this") is recorded when the upgrade is applied,
and `look` leaves it out from then on: a document comes up again only for a remark that is
new. `docs/devdocs.json` also keeps, under `skills.history`, every piece that was skipped
and the reason with whose word it was. Read it before you ask anything. A piece that
`look` shows as skipped with the reason of an earlier upgrade is settled: say it in one
line and go on. Asking the same thing at every
upgrade teaches the user that their answers do not hold.

**An upgrade changes the form of the documents, not what was decided in them.** Do not
reopen a decided item of the register, a confirmed design, an agreed requirement or a
proposal the user turned down, because a newer version could express it another way. A
note whose "Do" is "nothing in the documents" is told to the user in one line and skipped;
it is not turned into a question such as "shall I rewrite this as the new kind of
document?". The user asks for that when they want it.

## 2. Tell the user, and agree on the order

For each piece, find out first what it means here: follow the "Find" of the note and count
(how many entries, which questions, which areas). Then tell the user, in their words and
shortly: what changed in the skills, what that means for their documents with the numbers,
what you propose, and which pieces need their knowledge or their word. A piece that concerns
nothing in this project is said in a line and skipped.

Put what needs deciding as a choice between named answers (A, B) that differ in substance,
each with what follows from it, and with the context right beside the question. "A: as
shown, B: something to change" is not a choice; a draft is shown for reading, with the
points you are unsure of asked one by one, with the tool's own way of asking a question
with answers to pick from when it has one (`AskUserQuestion` in Claude Code, `ask_user` in Gemini CLI, `request_user_input` in Codex where the mode offers it, the question dialog of Antigravity). What is to be
read goes into the document and is rendered; do not paste it into the chat together with
the questions. The owning skill says how its questions are asked; follow it.

## 3. Do each piece

The work is content, and it is done with the skill that owns the document: the decision
register with track-decisions, requirements with write-requirements-spec-html or
extract-requirements, and so on. Read that skill; its rules are the new rules.

- **Do not fill in what you do not know to make a check pass.** A missing reason, a
  background, a business need comes from a record, a document or the user. Where none of
  them gives it, ask; what the user cannot say becomes a question in the register.
- Keep what was agreed. Bringing a document up to date adds what was missing and corrects
  what the new rule shows to be wrong; it does not rewrite what the user confirmed. A change
  to a requirement gets its history entry as always, with the user as the one who made it.
- **Render the document right after you changed it**, with the renderer of the skill that
  owns it, and tell the user where to look. The user reads the page, not the source: a
  change that is only in the source has not reached them, and they will rightly say nothing
  was done. `apply` at the end renders everything once more; it is not a reason to wait.
- A piece is `done` only after the page shows it. Check the renderer's output for remarks
  that are still there (a waiting question still without context means one was missed).
- After each piece:

```bash
python3 <skill-dir>/scripts/upgrade.py done U-02 --note "context written for DEC-001 to DEC-007; DEC-003 made a choice of two"
python3 <skill-dir>/scripts/upgrade.py skip U-04 --reason "no archived file came from an ignored place"
python3 <skill-dir>/scripts/upgrade.py skip U-03 --reason "Kim: the business requirements of the billing area wait until January"
```

  `skip` is for what does not apply and for what the user decided against or put off; the
  reason says which, and on whose word. A document that does not pass cannot be skipped.

## 4. Apply

```bash
python3 <skill-dir>/scripts/upgrade.py apply
```

It refuses while a piece is open. Then it renders every document again with the installed
version, writes the navigation page and the index, and records the version in
`docs/devdocs.json` together with what was done and what was skipped, so that a later reader
sees which gaps were left on purpose. Test specifications and meeting briefs are not
rendered again from here; a test specification takes the new form when it is next edited.

Tell the user what changed and where to look (`docs/index.html`). Nothing is committed: the
user reviews the changes and commits them.

## What not to do

- Do not run `apply` to get rid of the notice. The notice is there because work is open.
- Do not mark a piece done that you only looked at.
- Do not change the format of source files by hand to match a newer version; the owning
  skill's rules and renderer say what the format is.
- Do not commit or push.
