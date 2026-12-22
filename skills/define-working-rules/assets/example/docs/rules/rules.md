# Online shop: working rules

Working rules · [HTML version](rules.html)

How the team of the online shop works together: version control, issues, and the tools it talks and keeps things in.

- Status: Draft
- Version control: Git
- Hosting: GitHub · https://github.com/example-org/online-shop
- Default branch: `main`
- Issue tool: GitHub Issues · https://github.com/example-org/online-shop/issues

A rule binds once someone agreed to it; the name and the date are beside it. A proposed rule binds nobody yet. An open point is not decided: ask, do not pick the usual answer.

## Roles

| Role | Who | Does |
|---|---|---|
| Author |  | Opens the issue or takes one, makes the change on a branch, opens the pull request. |
| Reviewer | Lee | Reads every pull request and approves it or asks for changes. |
| Maintainer | Kim | Merges approved pull requests and creates release tags. |

## Rules

### Branches

| ID | Rule | Binds | State |
|---|---|---|---|
| WR-001 | Every change is made on a branch taken from `main`; nobody commits to `main` directly.<br>`main` is what gets deployed. | Everyone | Agreed (Example team, 2026-12-12) |
| WR-002 | A branch belongs to one issue and is deleted after it is merged. | Everyone | Agreed (Example team, 2026-12-12) |

### Commits

| ID | Rule | Binds | State |
|---|---|---|---|
| WR-003 | The first line of a commit message says what changed, in the imperative, and ends with the issue number in brackets. | Everyone | Agreed (Example team, 2026-12-12) |

### Review

| ID | Rule | Binds | State |
|---|---|---|---|
| WR-004 | A pull request is merged only after the reviewer approved it. | Everyone | Agreed (Example team, 2026-12-12) |
| WR-005 | A change to a file under `docs/**/source/` is reviewed together with the documents rendered from it.<br>The source and the rendered document must not drift apart. | Everyone | Agreed (Example team, 2026-12-12) |

### Merging

| ID | Rule | Binds | State |
|---|---|---|---|
| WR-006 | How a pull request is merged: merge commit, squash or rebase.<br>DEC-029 | Everyone | Open |

### Releases

| ID | Rule | Binds | State |
|---|---|---|---|
| WR-009 | A release is marked with a tag on `main`, created by the maintainer. | Everyone | Proposed (DEC-030) |

### Issues

| ID | Rule | Binds | State |
|---|---|---|---|
| WR-007 | An issue that implements or changes a requirement names the requirement id (`REQ-...`) in its Requirements field.<br>So that a change can be traced to what was agreed. | Everyone | Agreed (Example team, 2026-12-12) |

### Agents

| ID | Rule | Binds | State |
|---|---|---|---|
| WR-008 | An agent commits on a branch and never pushes, merges or opens a pull request without being told to for that change. | Agents | Agreed (Example team, 2026-12-12) |

## Formats and templates

### Branch name

- Shape: `<type>/<issue number>-<short-name>` (required)
- Pattern: `^(feature|fix|docs)/[0-9]+-[a-z0-9]+(-[a-z0-9]+)*$`
- Right: `feature/123-cancel-order`
- Right: `fix/131-refund-amount`
- Wrong: `Feature/123`
- Wrong: `cancel-order`
- Note: `type` is feature, fix or docs.

### Commit message

- Shape: `<what changed> (#<issue number>)` (required)
- Pattern: `^\S.{0,71} \(#[0-9]+\)$`
- Right: `Refuse cancelling a shipped order (#123)`
- Wrong: `fixed stuff`
- Wrong: `(#123)`
- Note: The issue number goes at the end. A line that starts with `#` is a comment to git and is dropped when the message is written in an editor.

### Issue reference

- Shape: `#<issue number>` (required)
- Pattern: `#[0-9]+`
- Right: `#123`

### Issue: Bug

Something works differently from what the documents say.

| Field | Required | What to write |
|---|---|---|
| What happened | ● | What you did and what you saw. |
| What should have happened | ● | With the document that says so, if you know it. |
| Requirements |  | The requirement ids this touches (REQ-...). |

### Issue: Change

Something has to be built or changed.

| Field | Required | What to write |
|---|---|---|
| What is needed | ● | In the words of the person who asked. |
| Requirements | ● | The requirement ids (REQ-...). A change no requirement asks for goes to the requirements first. |

### Change request

| Field | What to write |
|---|---|
| What changed | In two or three sentences. |
| Issue | Closes #... |
| Requirements | The requirement ids this implements or changes. |

- [ ] The tests pass
- [ ] Documents rendered again when a file under docs/**/source/ changed

## Tools

### Slack (`slack`)

Day to day talk in the team and with the customer's project members. Nothing is decided here: a decision goes to the decision register.

- How an agent gets there: Connector (MCP): Slack connector (checked 2026-12-12)
- An agent may: Read: yes · Write: only after asking. Never posts in #shop-customer.
- How to point to it: The link of the message (Copy link), with the date and who wrote it.
- Where secrets are kept: The connector signs in as the person using it; no token is kept in the project.
- Address: https://example-org.slack.com

| Place | What is there | Address |
|---|---|---|
| #shop-dev | Talk among the developers | C0000000001 |
| #shop-customer | Questions to the customer and their answers | C0000000002 |

### GitHub (`github`)

The code, the issues and the pull requests.

- How an agent gets there: Command line: gh (checked 2026-12-12)
- An agent may: Read: yes · Write: only after asking
- How to point to it: The issue or pull request number with its link.
- Address: https://github.com/example-org/online-shop

| Place | What is there | Address |
|---|---|---|
| Issues | Bugs and changes | https://github.com/example-org/online-shop/issues |

### Customer wiki (`wiki`)

The customer's own manuals and business rules.

- How an agent gets there: No connection
- An agent may: Read: no · Write: no. The user reads it and brings what is needed.
- How to point to it: The page title and the date it was read.

Places that must not be shared are kept in docs/local/rules/ on each person's computer and are not in this document.

## History

| Date | Change | Based on | By |
|---|---|---|---|
| 2026-12-12 | First version, from what the repository showed and what the team confirmed. | Team meeting on working rules | Kim |
