---
name: finish-implementation
description: Closes a piece of implementation work by bringing the requirements up to date with what was built. Works out which requirements the work implemented, takes the changed files from git, reads the code against each acceptance criterion, records on each requirement whether it is built or partly built and in which files, and reports what still has to follow (test specifications to update, places where the code departs from a design, behaviour no requirement asks for). Use when the user says a feature, a task or a requirement is implemented, finished or ready for review, at the end of a coding task before the pull request in a project that keeps its requirements under docs/requirements/, or asks to update the documents after coding. Run it as the last step of implementing. Does not change what a requirement says, does not write tests, and does not commit.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Finishing an implementation

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

When code is written, the documents fall behind unless someone closes the loop. This skill
is that last step. It records on each requirement **where it is now built**, so that later
a change to the requirement leads straight to the code (`find-dev-docs`, `devdocs.py
impact`), and it says out loud what the work left open.

It records facts about the code. It never edits what a requirement says: the statement,
the acceptance criteria and the status are untouched, and no history entry is added, so
documents confirmed against the requirement are not flagged as out of date.

## 1. What was the work for

If `docs/requirements/source/` does not exist, this project keeps no requirements with
these skills: say so in one line and stop. There is nothing to bring up to date.

Find the requirements this work was meant to implement:

- from what the user said or the task they were given (a plan task `W-...` names its
  requirements, an issue or a branch name may carry an id),
- otherwise from the code itself: read the change and look the behaviour up in the
  requirements (`find-dev-docs`).

Tell the user the list in one message and let them correct it. Do not go on with a guess.

Work that implements no requirement is normal (a refactoring, a build fix, a dependency
update): say so, record nothing, and skip to step 5. But **new behaviour that no
requirement asks for** is not normal: do not attach it to the nearest requirement. Say what
it is and that it has no requirement; whether it becomes one is for a requirements
discussion or the decision register.

## 2. What changed

```bash
python3 <skill-dir>/scripts/finish.py changed
```

`<skill-dir>` is the folder this file is in; run it from the project root. It lists the
files this work added, changed or deleted compared with the branch it started from, and
what is not committed yet. `--base <branch>` names the starting branch when it is not the
repository's main one. Outside git, ask the user which files the work touched (in a
Subversion working copy `svn status` shows only what is not committed yet, which is not the
whole work). When the code is in another repository than the documents, run `changed` with
`--root` at that repository, and `record` and `check` here, where the documents are.

Read the changes; a file name does not tell you which requirement it serves.

## 3. Read the code against the requirement

For each requirement, take its acceptance criteria one by one and find the code that makes
each true. Use three answers only:

- **in the code**: say where,
- **not found**: nothing in the code does this,
- **cannot tell**: it depends on something you cannot read (another system, configuration
  of an environment, data).

This is reading, not testing. Say so in the report; a criterion being "in the code" does
not mean it works.

Then the state:

| State | When |
|---|---|
| `built` | Every criterion is in the code |
| `partial` | Some are in the code; some are not found or cannot be told |
| `not_built` | The work did not get to it after all |

A requirement with no acceptance criteria cannot be judged this way. Record `partial`, say
that it has none, and that agreeing them is the next thing to do for it.

**When the code does something else than the requirement says** (a different limit, a
different rule), do not record it as built and do not adjust the requirement to match the
code. Tell the user both; one of the two has to change, and that is their decision.

### The checks of the coding rules

When the project has coding rules (`docs/rules/coding/`), the work is not finished before
the commands they require were run on it:

```bash
python3 <skill-dir>/../define-coding-rules/scripts/coding.py checks
```

prints them, one per line (`--target <key>` in a project with several repositories). Run
each from the top of the repository and tell the user the result of each, by name. A
required command that fails means the work is `partial` at most; a recommended one that
fails is reported and does not change the state. Do not skip a command because it is slow,
and do not report one as passed that you did not run. When the rules list no command, say
that nothing checks the code yet.

## 4. Record

```bash
python3 <skill-dir>/scripts/finish.py record REQ-ORD-001 --state built \
  --files src/order/cancel.ts src/order/refund.ts
```

- `--files` are the files the requirement is implemented in: the ones that carry its
  behaviour. Leave out tests, generated files and files that only changed in passing. They
  are added to the files already recorded.
- `--drop` removes recorded files that no longer implement it. Files that no longer exist
  are removed by the command itself, and it says which.
- A file that serves several requirements is recorded on each.
- When the project has a module design (`docs/design/modules/`), also write into each
  module that was built its `files`: the files that module is in. Then render the module
  design. If the code does something the module's steps do not say, or the other way
  round, do not smooth it over: tell the user which of the two is right has to be decided.

Then render the requirements, so that the document shows the new state. The command is enough;
the skill `write-requirements-spec-html` need not be read for it:

```bash
python3 <skill-dir>/../write-requirements-spec-html/scripts/render_spec.py docs/requirements
```

## 5. Say what is left

```bash
python3 <skill-dir>/scripts/finish.py check
```

It lists recorded files that have since disappeared (moved or renamed by this work: fix
those records now) and agreed requirements that say nothing about being built.

Then tell the user, briefly:

- which requirements are now built, and which only partly, with the criteria that are not
  found or cannot be told,
- **tests**: the changed files whose test specifications have to be brought up to date,
  with the test skills, from the code as it is now. Whether the requirement as a whole is
  met is not shown by those; it is checked against the acceptance criteria in system and
  acceptance testing,
- **design**: where the code departs from the architecture, the database design or a
  process (a table that is not in the design, a step done in another order). Do not change
  the design documents from here; name the place and let the user decide which side
  follows,
- **behaviour with no requirement**, from step 1,
- anything the work showed to be undecided, which belongs in the decision register.

## What not to do

- Do not change a requirement's statement, acceptance criteria, status or history.
- Do not record `built` because the code compiles, the tests pass, or the user is in a
  hurry. It means every criterion was found in the code.
- Do not write or run tests from this skill, and do not edit design documents.
- Do not commit or push.
