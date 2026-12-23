---
name: define-coding-rules
description: Settles what the code of a project has to satisfy and writes it under docs/rules/coding/, per repository. Records the stack with its versions (from the architecture design), the commands that must pass (format, lint, type check, tests) with the configuration files that are their rule, and the rules no tool checks (names of business terms, structure, error handling, logging, how tests are written), each with who agreed and whether it is required or recommended. Names a design document already fixes are pointed to, not repeated. Generates a block for AGENTS.md, CLAUDE.md or GEMINI.md so that agents write code the same way in every session. Use after the architecture design, when the user asks for coding rules, a coding standard, code conventions, naming rules, a style guide, lint or test rules, or wants agents to follow the team's conventions; also when such a rule changes. It reads the configuration the repository has; it does not choose tools or write their configuration.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Coding rules

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop.

`<skill-dir>` in the commands below is the folder of this skill, the one this file is in.

An agent that writes code without the team's conventions picks its own, and picks different
ones in the next session: another name for the same business term, another way to report an
error, a test where the last one had none. This skill settles the conventions with the user
once and writes them where people and agents read them.

It comes after the architecture design, which decides the language and the framework, and
it is kept per repository, with the repositories of the working rules
(`define-working-rules`) when the project has several.

## Three kinds of rule, three places

| Kind | Where the rule lives | What this document holds |
|---|---|---|
| **What a tool checks**: formatting, lint, types, tests passing | The configuration file of the tool | The command to run and the name of the configuration file. Nothing else: do not restate in prose what a linter already enforces, the two would drift |
| **What no tool checks**: the name of a business term, which layer may call which, how an error is reported, what a test must show | This document | One sentence per rule, with who agreed and whether it is required or recommended |
| **What a design already fixes**: tables and columns, code values, API paths and error codes, screen messages | That design document | A pointer. Code takes the name from there and does not invent one |

## What this skill does not do

- It does not choose a formatter, a linter or a test framework, and it does not write or
  change their configuration. When the repository has none, that is a decision for the
  user; say so and record it as open.
- It does not make conventions up. What the repository shows is a habit to ask about; what
  is usual for the language is a proposal at most.
- It does not run the checks as part of rendering. The agent that changes code runs them.

## The rules are the team's, not yours

Every command and every rule is in one of three states, as in the working rules:

| State | In the source | Effect |
|---|---|---|
| **Agreed** | `"agreed": { "by": "Kim", "on": "2026-12-12" }` | Binds. Goes into the block for agents |
| **Proposed** | no `agreed`, and `"decisions": ["DEC-014"]` with the id of a proposal in the decision register | Shown as a proposal. Binds nobody. Not given to agents |
| **Open** | `"undecided": "what is open"` with the id of a question in the decision register | Agents are told to ask |

Write `agreed` when the user said yes to that rule, in whatever words: "yes", "that one",
"I'd like it that way", or stating the rule themselves. Not when they said nothing about it. When nobody can decide yet,
register a question with `track-decisions` (`raised.doc` is `rules`) and enter the point as
open; do not fill it with what most projects do.

**A proposal the user has not answered stands in the decision register.** Ask about each
rule as you propose it; what the user agrees to in the conversation gets `agreed` and needs
nothing more. What is left without an answer when you deliver is not kept in this document
alone, where nobody is asked about it: register it with `track-decisions` as a proposal
(`raised.doc` is `rules`), **one item for the rules of one topic**, not one for each rule,
with the rules and their ids in its text, so that the user can answer "all of them" or
"all but CR-007, which should say ...". List its id under `decisions` of every rule and
check it covers. When the item is answered, carry the answer here: `agreed` with who
answered and when for the rules that were approved; a rule that was not approved is taken
out or written as it was decided. The renderer says when a proposal is in no item of the
register, and when an item is answered and the rule still waits.

## Workflow

1. Read what is decided and what the repository shows
2. Write the stack and the commands
3. Propose the rules no tool checks, and have them agreed
4. Settle the names
5. Render, and generate the block for agents
6. Verify, then deliver

## 1. Read

- **The architecture design** (`docs/design/architecture/`): the components this code is
  and their technology with versions. If it does not exist, ask the user what the code is
  written in; do not conclude it from file endings alone.
- **The working rules** (`docs/rules/`): the repositories. One target per repository.
- **The repository**:

```bash
python3 <skill-dir>/scripts/coding.py look --root <folder of the repository>
```

  It lists manifests and version files, declared scripts, configuration files of tools
  that check code, and pipelines. These are names, not rules: open the files, and read a
  version from the manifest or lock file, never from memory.
- **The code**, when there is some: how business terms are named, how layers are cut, how
  errors travel, where tests are and what they look like. Note what is consistent and what
  is done two ways; the second is a question for the user.

## 2. Stack and commands

One file per repository, `docs/rules/coding/source/targets/<key>.json`; `main.json` when the
project has one repository, otherwise the key of the repository in the working rules.

```json
{
  "key": "main", "name": "Online shop",
  "components": ["app"],
  "stack": [
    { "name": "Language", "value": "TypeScript", "version": "5.9", "source": "package.json" }
  ],
  "checks": [
    { "key": "lint", "name": "Lint", "command": "npm run lint", "config": ["eslint.config.js"],
      "when": "Before every commit", "level": "must", "seen_on": "2026-12-12",
      "agreed": { "by": "Kim", "on": "2026-12-12" } }
  ],
  "terms": [],
  "rules": []
}
```

- `components`: keys of the architecture design. Their product and version are shown from
  there and are not typed again. `stack` adds what the architecture does not name (the
  language under a framework, the build tool, the test framework), each with the `version`
  the repository really uses and `source`, the file you read it in. A missing version is a
  warning for a draft and refused for confirmed rules: the version decides which code is
  valid and which calls are deprecated.
- `checks`: the commands a change has to pass, exactly as run from the top of the
  repository. Take them from the declared scripts or the pipeline, not from what the tool
  is usually called with. `config` names the files that are the rule for what the command
  checks; the renderer refuses a file that is not there. **Run each command once before
  writing it down** and put the day in `seen_on`; a command that does not exist or fails
  for reasons unrelated to the code is a finding to tell the user, not an entry.
  `level` is `must` or `should`; `when` says at which point (before a commit, before a
  change request).
- If the repository has no check at all for something the user expects (no tests run, no
  linter), do not add a tool. Record an open point under the matching topic.

## 3. Rules no tool checks

Go through the topics. For each, say what you found in the code, propose the smallest rule
that settles it, and ask. One sentence that a reviewer can check on a change. Give `why`
when it is not obvious, and a short `good` and `bad` example where the sentence alone leaves
room.

```json
{ "id": "CR-003", "topic": "structure",
  "rule": "A request handler calls a service; only a service calls a repository; a repository contains no business rule.",
  "why": "So that a rule of the business is found in one layer.",
  "level": "must", "agreed": { "by": "Kim", "on": "2026-12-12" } }
```

| Topic | What to settle |
|---|---|
| `naming` | How a business term is written in code, and that it is written one way. Language-level casing belongs to the linter |
| `structure` | Which part may call which; where a business rule lives; where new code of a kind goes |
| `errors` | How a failure is reported upward and to the caller; which errors are answered with which code of the API design |
| `logging` | What is logged at which level, and what never is (personal data, secrets) |
| `tests` | What must come with a change, where tests live, how they are named, what they may depend on |
| `comments`, `dependencies`, `security`, `other` | When the team has a rule there |

- `id`: `CR-001` and up, unique over all repositories of the project, never reused.
- `level`: `must` when left out; `should` for a rule kept unless there is a reason, which
  is then said. Ask which is which. A document where everything is required is not read.
- `checked_by`: the key of a check, when a tool does enforce part of the rule after all.
- The renderer expects something under `naming`, `structure`, `errors` and `tests`: a rule
  or an open point. That is a prompt to ask, not to invent.
- Do not write rules that repeat the language's common practice or the linter's defaults.
  A rule earns its place when two reasonable developers would do it differently.

## 4. Names

Most names in code are already decided elsewhere. The document lists, for the design
documents this project has, what is taken from each (entities, tables and columns from the
database design; values from the code definitions; paths, fields and error codes from the
API design; labels and messages from the screen design). Nothing is entered for that.

What remains are business terms that appear in code and in no design: enter them under
`terms` as `{ "term": "Check-in", "name": "checkIn", "note": "" }`. A term must be in the
glossary of the requirements, so that it has one definition; when it is not, have it added
there first (`write-requirements-spec-html`). The name is the user's to confirm.

## 5. Render and generate

```bash
python3 <skill-dir>/scripts/render_spec.py docs/rules/coding
python3 <skill-dir>/scripts/coding.py agents
python3 <skill-dir>/scripts/coding.py agents --write AGENTS.md
```

```text
docs/rules/coding/
├── coding.html, coding.md      one tab per repository
└── source/                     the only place to edit
    ├── project.json            title, lang, summary, status, history
    └── targets/<key>.json
```

The block for agents holds the stack with versions, the commands to run before a change is
called finished, the agreed rules, where names come from, and what is open. Show it to the
user and write it into `AGENTS.md` of that repository only when they agree
(`--target <key>` in a project with several). `AGENTS.md` also where the repository has a
`CLAUDE.md`: Claude Code then needs a line `@AGENTS.md` in that file, and the command and
every render say when it is missing. Show the user the line and add it when they agree; do
not create a `CLAUDE.md` for the block. It has its own marker lines, so it sits next
to the block of the working rules in the same file. Every render warns when the block in a
file is older than the source or was never written.

`coding.py checks` prints the commands one per line; `finish-implementation` uses it to run
them before work is recorded as finished.

## 6. Verify

- Every version was read from a file of the repository, and every command was run.
- Every agreed sentence is one the user said yes to.
- No rule restates what a configured tool enforces, and no name is listed that a design
  document already fixes.
- Read the warnings: proposals in no item of the decision register, answers of the register
  not carried here, open points without a question, topics with nothing.

Tell the user what is agreed, what is proposed, what is open and who has to answer, and
which checks the repository lacks.

## When something changes

A new version of the language or framework changes the architecture design first, then
this document follows. A changed rule needs a new agreement and an entry in the history of
`project.json`. Then render and write the block again. Code written under the old rule is
not rewritten by this skill; tell the user where the old form is still in use.

## Language

The document is written in the language of `project.json` (`lang`). Commands, file names,
identifiers and examples of code stay as they are.
