---
name: define-working-rules
description: Settles how a project team works together and writes it under docs/rules/ as rules people and agents both follow. Covers version control (Git or Subversion, with branches, commits, review, merging, releases), the hosting service and issue tool (GitHub, GitLab, Bitbucket, Redmine, Jira and others) with issue and pull request templates where the service reads them from the repository, formats of branch names and commit messages with a checker, and the tools the team talks and keeps things in (Slack, mail, wiki) with where things are, how an agent reaches each and what it may do there. Records who agreed to each rule, leaves what is not decided open, and generates a rules block for AGENTS.md, CLAUDE.md or GEMINI.md. Use when the user wants branch rules, commit rules, a git workflow, PR or issue templates, agent rules for the repository, or to record which tools the team uses and where things are; also when such a rule changes. It writes rules; it does not commit, push or change settings of a service.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Working rules

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop.

`<skill-dir>` in the commands below is the folder of this skill, the one this file is in.

Every team works differently: Git here, Subversion there; GitHub, GitLab, Bitbucket or a
server of the customer; issues in the hosting service or in Redmine; talk in Slack or by
mail. An agent that joins a project knows none of it and fills the gaps with what is usual,
which is how a branch gets a name nobody uses and a commit goes where it should not.

This skill settles the rules with the user once, writes them down so that people can read
them (`rules.html`, `rules.md`), and generates from the same source what tools consume: a
block for the rules file agents read, and the templates the hosting service reads.
Afterwards the rules do the work; this skill is called again only when a rule changes.

What the code itself has to satisfy (versions, lint and test commands, naming, structure)
is not here: that is `define-coding-rules`, written after the architecture design.

It is separate from `init-dev-docs`, which sets a project up for the documents once. Rules
change during a project, and they apply to projects that never ran the setup.

## What this skill does not do

- It does not create a repository, commit, push, open change requests or issues. Agents
  doing that work follow the rules written here.
- It does not change settings of a hosting service or a server (branch protection, hooks,
  permissions). It writes down what is wanted and tells the user who has to set it.
- It never writes a password, a token or a key. It writes where one is kept.

## The rules are the team's, not yours

You propose; a person agrees. Every rule in `rules.json` is one of three things:

| State | In the source | Effect |
|---|---|---|
| **Agreed** | `"agreed": { "by": "Kim", "on": "2026-12-12" }` | Binds. Goes into the block for agents |
| **Proposed** | a rule without `agreed`, and `"decisions": ["DEC-014"]` with the id of a proposal in the decision register | Shown as a proposal. Binds nobody. Not given to agents as a rule |
| **Open** | `"undecided": "what is open"` with the id of a question in the decision register | Shown as not decided. Agents are told to ask |

- Write `agreed` when the user said yes to that rule, in whatever words ("yes", "that one",
  "I'd like it that way", or stating the rule themselves), with their name and today's
  date, or the name and date they report for an earlier agreement. Never mark your own
  proposal as agreed, and never agree to a list in bulk because the user said "looks fine"
  to something else.
- When the user cannot decide (the hosting is not chosen, nobody settled how to merge), do
  not fill in the usual answer "for now". Enter the point with `undecided`, register the
  question with `track-decisions` (who has to answer; `raised.doc` is `rules`), and go on
  with what can be decided.
  A wrong rule that looks settled is worse than a visible gap.
- What the repository shows is a habit, not a rule. Say what you saw and ask.
- A proposal the user has not answered stands in the decision register. What the user
  agrees to in the conversation gets `agreed` and needs nothing more. What is left without
  an answer when you deliver is not kept in this document alone, where nobody is asked
  about it: register it with `track-decisions` as a proposal (`raised.doc` is `rules`), one
  item for the rules of one topic, not one for each rule, with the rules and their ids in
  its text, so that the user can answer "all of them" or "all but WR-007, which should say
  ...". List its id under `decisions` of every rule it covers. When the item is answered,
  carry the answer here: `agreed` with who answered and when for the rules that were
  approved; a rule that was not approved is taken out or written as it was decided.

## Workflow

1. Look at what exists
2. Settle the foundation: version control, hosting, issue tool
3. Propose the rules and formats, and have them agreed
4. Record the tools of the team
5. Render, and generate the block for agents and the templates
6. Verify, then deliver

## 1. Look at what exists

```bash
python3 <skill-dir>/scripts/rules.py look
```

Read only. It prints the version control system, the remotes (credentials inside an address
are taken out), the default branch, branch names, the last commit subjects, the tags, and
the templates and rule files already there. Read `docs/rules/source/` if it exists: then
this is a change, not a start. Read `AGENTS.md` or `CLAUDE.md` for the project facts.

## 2. The foundation

Three facts decide which rules are possible. Take them from what step 1 shows and confirm
with the user; ask for what cannot be seen.

- **Version control**: `git`, `svn` or `none`. Read `references/git.md` or
  `references/svn.md` for the one in use; the two need different questions.
- **Hosting**: `github`, `gitlab`, `bitbucket-cloud`, `bitbucket-dc`, `other` (with its
  name) or `none`. An address that is not one of the public services does not tell the
  product: ask.
- **Issue tool**: `github`, `gitlab`, `jira`, `redmine`, `backlog`, `other` or `none`.

When one of them is not decided yet, leave the value out and list the id of the registered
question under `decisions` at that place. Then:

| Not decided | What can still be settled | What waits |
|---|---|---|
| Hosting and issue tool | Commit content, unit of a change, who reviews, how a requirement is named | Templates, the way of merging, protection of branches |
| Issue tool only | Branches, commits, review, merging | The issue reference format, issue templates |
| Version control itself | Nothing of this skill but the tools of the team (step 4) | Everything else. Say so and stop there; do not create a repository |

## 3. Rules and formats

Go through the topics of the reference for the version control in use. For each, present
the smallest rule that works as a proposal, in one sentence a person can follow and someone
else can check. Give the reason when it is not obvious (`why`). Add stricter or further
rules only when the user asks for them or the repository shows the team already works so.

`docs/rules/source/rules.json`:

```json
[
  { "id": "WR-001", "topic": "branch",
    "rule": "Every change is made on a branch taken from `main`; nobody commits to `main` directly.",
    "why": "`main` is what gets deployed.",
    "agreed": { "by": "Kim", "on": "2026-12-12" } },
  { "id": "WR-006", "topic": "merge",
    "undecided": "How a pull request is merged: merge commit, squash or rebase.",
    "decisions": ["DEC-031"] },
  { "id": "WR-008", "topic": "agents", "for": ["agents"],
    "rule": "An agent commits on a branch and never pushes, merges or opens a pull request without being told to for that change.",
    "agreed": { "by": "Kim", "on": "2026-12-12" } }
]
```

- `id`: `WR-001` and up. A number is never reused; a rule that is dropped is removed and
  its number stays unused.
- `topic`: `branch`, `commit`, `review`, `merge`, `release`, `issue`, `documents`,
  `agents`, `communication`, `other`. With Git or Subversion the renderer expects something
  under `branch`, `commit`, `review` and `merge`, and under `issue` when there is an issue
  tool: a rule, or an open point.
- `level`: `must` when left out: no exception without changing the rule. `should` for a
  rule the team keeps unless there is a reason; the document and the block for agents mark
  it as recommended, and an agent that sets it aside says which rule and why. Ask the user
  which rules are which. Forms that tools and other people rely on (how an issue is
  referenced, what a commit message contains) are usually `must`; how work is cut up or
  named is often `should`. Too many `must` rules slow a team down and get ignored as a whole.
- `for`: `["people", "agents"]` when left out. Use `["agents"]` for what only an agent is
  told (what it may do unasked).
- Two rules this plugin needs, to propose in every project that keeps its documents here:
  an issue names the requirement ids it serves, and a change under `docs/**/source/` is
  reviewed together with the documents rendered from it.

`docs/rules/source/formats.json` holds what has a form: `branch`, `commit`,
`issue_reference`, `tag`. Each has `shape` (in words), `pattern` (a regular expression),
`examples` and `counter_examples`, and a `level` like a rule (`must` when left out). The
renderer tests every example against the pattern, so the document cannot show an example
the rule refuses. `rules.py check` stops on a `must` format and only warns on a `should` one.

```json
{ "branch": { "shape": "<type>/<issue number>-<short-name>",
              "pattern": "^(feature|fix|docs)/[0-9]+-[a-z0-9]+(-[a-z0-9]+)*$",
              "examples": ["feature/123-cancel-order"], "counter_examples": ["Feature/123"] } }
```

`docs/rules/source/templates.json` holds what an issue of each kind and a change request
must say: `issues` (`key`, `name`, `about`, `fields` with `label`, `hint`, `required`) and
`change` (`sections`, `checklist`). Write it in the language the team writes issues in.

`docs/rules/source/project.json` holds the foundation, the roles and the history:

```json
{ "title": "Online shop: working rules", "lang": "en", "status": "draft",
  "summary": "How the team works together.",
  "vcs": { "system": "git", "hosting": "github", "url": "https://github.com/example-org/online-shop", "default_branch": "main" },
  "issues": { "tool": "github", "url": "https://github.com/example-org/online-shop/issues" },
  "roles": [ { "role": "Reviewer", "who": "Lee", "does": "Reads every pull request and approves it or asks for changes." } ],
  "history": [ { "date": "2026-12-12", "summary": "First version.", "source": { "kind": "meeting", "label": "Team meeting" }, "by": "Kim" } ] }
```

For Subversion, `vcs` has `layout` (`trunk`, `branches`, `tags` as the paths are in this
repository) instead of `default_branch`. `status` becomes `confirmed`, with `confirmed_by`
and `confirmed_on`, when the user says the rules as a whole stand; that is refused while a
rule is still a proposal or a point is open.

See `assets/example/docs/rules/` for a complete source and what it renders to.

### A project with several repositories

Most projects have one repository, and then `vcs` at the top is all there is. When the
project really has several (a front end and a back end kept apart, a batch that stayed in
Subversion, a repository of the customer next to the team's own), each one is managed on
its own: list them under `repositories` in place of `vcs`.

```json
"repositories": [
  { "key": "web", "name": "Web shop", "holds": "The shop front end and its API.", "path": "../web",
    "vcs": { "system": "git", "hosting": "github", "url": "https://github.com/example-org/web", "default_branch": "main" } },
  { "key": "batch", "name": "Nightly batch", "holds": "The settlement batch taken over from the old system.",
    "vcs": { "system": "svn", "hosting": "other", "hosting_name": "Company Subversion server",
             "layout": { "trunk": "trunk", "branches": "branches", "tags": "tags" } } }
]
```

- A rule holds for every repository unless it says `"repositories": ["web"]`. The renderer
  expects the needed topics for each repository by its own version control, so a Git
  repository and a Subversion one each get their branch, commit, review and merge rules.
- `formats.json` may give a format per repository under `"repositories": { "web": { "branch": ... } }`;
  what is given there stands in place of the shared one for that repository.
- `path` is where the repository is checked out, relative to this project, when the team
  keeps them side by side. It is only used to write and compare generated files.
- Every command of `rules.py` but `look` then takes `--repository <key>`: the block for
  agents and the templates are generated per repository and written into that repository
  (`rules.py agents --repository web --write ../web/AGENTS.md`,
  `rules.py templates --repository web --write`, with `--into <folder>` when there is no `path`).
- Do not split one repository into several entries to give its folders different rules;
  that is a rule with a condition in its sentence.

## 4. The tools of the team

Other skills write down where something was said. `cite` on a tool is the team's form for
that (`rules.py cite slack` prints it), and the requirements and decision skills use it, so
settle it for every tool people quote from.

Read `references/tools.md`. Ask which tools the team uses for what, which places in them
matter, and for each what an agent may do. Check what is connected in this session before
writing how an agent gets there; a connection you did not try is `none`. Places that not
everyone with the repository may see go to `docs/local/rules/tools.json`.

## 5. Render and generate

```bash
python3 <skill-dir>/scripts/render_spec.py docs/rules
```

```text
docs/rules/
├── rules.html, rules.md        the rules, formats, templates and tools, for people
├── templates/                  template texts for a service that reads none from the repository
└── source/                     the only place to edit
    └── project.json, rules.json, formats.json, templates.json, tools.json
docs/local/rules/               never committed
├── tools.json                  places that must not be shared
└── tools.md                    generated from it
```

**The block for agents.** Print it, show it to the user, and write it only when they agree:

```bash
python3 <skill-dir>/scripts/rules.py agents
python3 <skill-dir>/scripts/rules.py agents --write AGENTS.md
```

It holds the agreed rules that bind agents, the foundation, the formats, the points that
are not decided ("ask, do not choose") and the tools with what is allowed. It goes into
`AGENTS.md`, also in a project that has a `CLAUDE.md`: Codex reads `AGENTS.md`, Claude Code
reads it where there is no `CLAUDE.md` and through a line `@AGENTS.md` where there is one
(`references/hosting.md` lists which agent reads which file, and where that was read). Do
not create a `CLAUDE.md` for the block. When the command or a render says that an agent
does not get the block, show the user the line it names and add it when they agree.
`--write` replaces only what is between its two marker lines and leaves the rest of
the file as it was; the first time it adds the block at the end. Run it again after every
change of the rules, or the agents follow the old ones.

**The templates.**

```bash
python3 <skill-dir>/scripts/rules.py templates
python3 <skill-dir>/scripts/rules.py templates --write
```

Without `--write` it lists what it would write and where. `references/hosting.md` says
which service reads which path and where that was read; for a service that reads no file,
the texts go to `docs/rules/templates/` and you tell the user that a person sets them up in
the tool. A template that exists and was not written by this skill is left alone and
reported: show the user both and let them choose.

**A check at commit time (optional).** Rules files are read, not enforced. For a Git
repository, `rules.py hook` prints a check that git itself runs on every commit, by people
and by any agent: the commit message and the branch name against the formats. A `must`
format stops the commit; a `should` format prints a warning and lets it through. Offer it;
write it (`rules.py hook --write`, to `.githooks/commit-msg`) only when the user wants it.
It does nothing until each person runs `git config core.hooksPath .githooks` once in their
clone, it needs `python3` where the commit is made, and it was tried on Linux only: say all
three. What must hold for everyone without exception (who may push to the default branch,
required approvals) is a setting of the hosting service, not of this check.

Committing the new files is the user's step. Say which files were written.

**Generated files must not fall behind.** Every render compares the block in the rules file
and the templates with the source and warns when one is older or was never written. An old
block means agents follow rules that were changed, so do not leave that warning standing:
show the user the new text and write it.

## 6. Verify

- Every sentence under an agreed rule is one the user said yes to. Read the list back when
  in doubt.
- `rules.py check branch <name>` and `rules.py check commit <message>` accept what the team
  really uses: try two real names from the history.
- The warnings of the renderer: proposals nobody agreed to, open points without a question,
  topics with nothing under them.
- `rules.py where <words>` finds a place the user mentioned.

Tell the user what is agreed, what is still a proposal, what is open and who has to answer,
which files were written, and which settings of the hosting service somebody has to make by
hand.

## When a rule changes

Change the source, never the generated files. A changed rule needs a new agreement: update
`agreed` with who agreed to the new wording and when, and add an entry to the history of
`project.json` with where the change came from. Then render, run `rules.py agents --write`
and `rules.py templates --write` again, and tell the user which existing branches, open
change requests or habits the change touches.

## Language

The document is written in the language of `project.json` (`lang`). Branch names, commit
formats, tool names and addresses stay as they are.
