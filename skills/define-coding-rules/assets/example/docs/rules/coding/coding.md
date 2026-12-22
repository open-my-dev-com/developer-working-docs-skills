# Online shop: coding rules

Coding rules · [HTML version](coding.html)

What code of the online shop has to satisfy: the commands that must pass and the rules no tool checks.

- Status: Draft

What a tool checks is not written out here: the command and its configuration are the rule. The rules below are the ones no tool checks. A rule binds once someone agreed to it; a proposed rule binds nobody yet; an open point is not decided, so ask.

## Online shop (`main`)

### Stack

| Part | Technology | Version |
|---|---|---|
| Language | TypeScript | 5.9 |
| Runtime | Node.js | 22 |
| Test framework | Vitest | 3 |

### Commands that must pass

Run from the top of the repository. Their configuration files are the rule for what they check.

| Check | Command | When | Level | State |
|---|---|---|---|---|
| Formatting | `npm run format:check` | Before every commit | required | Agreed |
| Lint | `npm run lint` | Before every commit | required | Agreed |
| Type check | `npm run typecheck` | Before every commit | required | Agreed |
| Tests | `npm test` | Before a pull request is opened | required | Agreed |

### Naming

| ID | Rule | Level | State |
|---|---|---|---|
| CR-001 | A business term has one name in code, the one listed under the business terms or fixed by the database design; no synonym and no abbreviation of it.<br>Searching for the term must find every place that handles it.<br>Right: `cancelOrder(orderNo)`<br>Wrong: `abortPurchase(id)` | required | Agreed (Example team, 2026-12-12) |
| CR-002 | A value of a code set is written as the constant generated from the code definitions, never as a literal.<br>Right: `OrderStatus.PAID`<br>Wrong: `"PAID"` | required | Agreed (Example team, 2026-12-12) |

### Structure

| ID | Rule | Level | State |
|---|---|---|---|
| CR-003 | A request handler calls a service; only a service calls a repository; a repository contains no business rule.<br>So that a rule of the business is found in one layer. | required | Agreed (Example team, 2026-12-12) |

### Error handling

| ID | Rule | Level | State |
|---|---|---|---|
| CR-004 | An error that the API design lists is raised with the code named there; an error it does not list is not answered with an invented code but reported as a gap in the design. | required | Agreed (Example team, 2026-12-12) |

### Logging

| ID | Rule | Level | State |
|---|---|---|---|
| CR-007 | Personal data (name, address, telephone number, e-mail address) is never written to a log. | required | Proposed (DEC-032) |

### Tests

| ID | Rule | Level | State |
|---|---|---|---|
| CR-005 | A change to a business rule comes with a test that fails without the change. | recommended | Agreed (Example team, 2026-12-12) |
| CR-006 | What share of the code tests have to cover, and whether the pipeline refuses below it. |  | Open (DEC-031) |

### Where names come from

A name that a design document fixes is taken from there and not invented in code.


## History

| Date | Change | Based on | By |
|---|---|---|---|
| 2026-12-12 | First version, from the configuration found in the repository and what the team confirmed. | package.json, eslint.config.js, tsconfig.json | Kim |
