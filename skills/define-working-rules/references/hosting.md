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
| Claude Code | `CLAUDE.md` (and `.claude/rules/*.md`); `AGENTS.md` only when `CLAUDE.md` imports it with a line `@AGENTS.md` | https://code.claude.com/docs/en/memory |
| Codex | `AGENTS.md` | not read at the product's own documentation; taken from a comparison by a third party (https://hidekazu-konishi.com/entry/agents_md_and_instruction_files_across_coding_agents.html). Check before relying on it |
| Gemini CLI | `GEMINI.md` by default | the same third-party comparison; check before relying on it |
| Antigravity | `AGENTS.md` or `GEMINI.md`, and `.agents/rules/*.md` | https://antigravity.google/docs/rules/ |

Use the file the project already has, the same one `init-dev-docs` wrote the project facts
into. When the team uses several agents, one `AGENTS.md` with `CLAUDE.md` importing it
keeps one copy of the rules; propose it, and let the user decide.
