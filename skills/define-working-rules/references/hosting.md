# Hosting services and issue tools: where templates go

What `rules.py templates` writes, and where that was read. Checked on 2026-12-12. When the
user's service is a different version or edition, read its documentation before relying on
a path, and say which page you read.

| Product | Issue template | Change request template | Read at |
|---|---|---|---|
| GitHub | `.github/ISSUE_TEMPLATE/<key>.md`, with `name` and `about` in the front matter, on the default branch | `.github/pull_request_template.md` | https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/about-issue-and-pull-request-templates |
| GitLab | `.gitlab/issue_templates/<key>.md`, on the default branch | `.gitlab/merge_request_templates/Default.md` (a file named `Default.md` is used unless the project settings set another default) | https://docs.gitlab.com/user/project/description_templates/ |
| Bitbucket Cloud | none as a file | `.bitbucket/pull_request_template.md`, or the "Default description" in the repository settings | https://support.atlassian.com/bitbucket-cloud/kb/pull-request-templates-in-bitbucket-cloud/ |
| Bitbucket Data Center | none as a file | none as a file: the description template is in the project or repository settings (from 7.13) | https://confluence.atlassian.com/spaces/BITBUCKETSERVER100/pages/1680278387/Create+a+pull+request |
| Redmine | none built in: a description template per tracker is an open feature request; some installations use a plugin | not applicable | https://www.redmine.org/issues/643 |
| Jira, Backlog, others | not checked | not applicable | ask the user, or read the product's documentation |

For every product without a file the repository can hold, the texts are written to
`docs/rules/templates/` and the user is told that a person sets them up in the tool or
pastes them. Do not write a file to a path you have not read about.

A template that already exists and was not written by this skill is never overwritten.
`rules.py templates` says so; show the user both texts and let them choose.

## Rule files agents read

| Agent | Reads | Read at |
|---|---|---|
| Claude Code | `AGENTS.md` where the folder and the folders above it have no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md`; with one of those it reads that file and leaves `AGENTS.md` unread, unless the file takes it in with a line `@AGENTS.md`. Also `.claude/rules/*.md`. Reading `AGENTS.md` by itself needs version 2.1.277 or later | https://code.claude.com/docs/en/memory |
| Codex | `AGENTS.md` | https://developers.openai.com/codex/guides/agents-md |
| Gemini CLI | `GEMINI.md` by default; another name, `AGENTS.md` among them, when `context.fileName` in `.gemini/settings.json` names it. A `GEMINI.md` can take a file in with a line `@AGENTS.md` | https://geminicli.com/docs/cli/gemini-md/ |
| Antigravity | `AGENTS.md` or `GEMINI.md`, and `.agents/rules/*.md` | https://antigravity.google/docs/rules/ |

The block goes into `AGENTS.md`: it is the one file every agent above can be brought to
read, so the rules exist once. Do not create a `CLAUDE.md` or a `GEMINI.md` for the block.

- A folder that has a `CLAUDE.md` needs the line `@AGENTS.md` in it, or Claude Code does not
  get the block. Every render and `rules.py agents --write` say when the line is missing.
  Show the user the line and add it when they agree; the file is theirs.
- A folder set up for Gemini CLI needs either the line `@AGENTS.md` in `GEMINI.md` or
  `AGENTS.md` under `context.fileName` in `.gemini/settings.json`. The same two say when
  neither is there.
- A project whose block is already in `CLAUDE.md` and that has no `AGENTS.md` works for
  Claude Code as it is. Leave it unless the user wants other agents to read the rules too;
  then write the block into `AGENTS.md`, take it out of `CLAUDE.md` and add the line.
