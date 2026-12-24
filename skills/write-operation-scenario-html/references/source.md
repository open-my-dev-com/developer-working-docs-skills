# The source files of the operation scenarios

Every field of `project.json`, of a scenario (a failure, routine work), of `organisation.json` and of `security.json`, with examples. Read it before you write or change one of them.

## project.json

`title`, `lang`, `summary`, `status` (`draft`, or `confirmed` with `confirmed_by` and
`confirmed_on` once no scenario is a candidate or a draft), `production` (the key of the
environment that is operated; `prod` when left out), `history`, `skipped`
(`[{"resources": [...], "reason": "...", "by": "Lee", "on": "2026-12-10"}]`), and
`environment_root`, `requirements_root`, `decisions_root` only when not under `docs/`.

## scenarios/S-01.json: a failure

```json
{
  "id": "S-01", "kind": "failure", "status": "confirmed", "confirmed_by": "Lee", "confirmed_on": "2026-12-10",
  "title": "The version just released returns errors", "severity": "1", "resources": ["service", "taskdef"],
  "cause": "The tasks run and are healthy, but the new version fails on requests.",
  "impact": "Orders fail or are slow from the release on.",
  "basis": "Production is available 99.5% of the month.", "requirements": ["REQ-COM-001"],
  "noticed": [ { "alarm": "alarm_5xx" }, { "how": "A member or the customer reports that the shop does not work" } ],
  "confirm": [
    { "look": "Time of the last release and time the alarm fired: `git log -1 ...`, `aws cloudwatch describe-alarm-history ...`",
      "pass": "The alarm fired 0 to 30 minutes after the release" },
    { "look": "`aws elbv2 describe-target-health ...`", "pass": "All `healthy` (otherwise it is S-02)" } ],
  "risk": "Taking a release back replaces all tasks. Do not use it while the database does not answer.",
  "platform": "If the new tasks never became healthy, the platform already put the previous revision back.",
  "by": "ops", "escalate": "dev", "tools": "Terraform, git", "permissions": "Permission set of the operator",
  "steps": [
    { "where": "Infrastructure repository", "do": "`git show HEAD~1:infra/env/prod/app.tfvars | grep image_tag`",
      "look": "The image tag of the previous release", "pass": "A tag, different from the current one",
      "else": "There is no previous release: call the developer on call." },
    { "release": "api", "where": "Operator's shell", "look": "`aws cloudwatch describe-alarms ...`, 10 minutes later",
      "pass": "`OK`", "else": "The release was not the cause: stop, and go back to the list." } ],
  "after": [ "The failed tag is not released again before the cause is known." ]
}
```

- **One cause per scenario.** If the first thing one would do is find out which of several
  things it is, it is several scenarios.
- `noticed`: an alarm of the environment design, or another way. A failure nobody would
  notice is a finding for the environment design: tell the user rather than inventing a
  way.
- `confirm`: checks that change nothing. Where a value means another scenario, say which.
- `risk`: what the response can make worse and when it must not be used.
- `{key}` in a text names a resource of the environment design; `S-03` becomes a link.
- `do` is a string or a list of lines. A command stands alone on its line.
- `{"release": "api", ...}` shows the rollback of that target from the release procedure
  of the environment design. `{"block": "key"}` inserts shared steps from
  `blocks/<key>.json` (`key`, `title`, `steps`); each document shows them written out.
- A restore from backup has `"restores": {"resource": "db", "from": "..."}` and an
  `objective`: `rto` and `rpo` with a basis, or `decisions` while nobody has said.
- `tested` (`on`, `by`, `result`) is written only after the response was really tried.

## scenarios/S-13.json: routine work

```json
{
  "id": "S-13", "kind": "routine", "status": "confirmed", "confirmed_by": "Lee", "confirmed_on": "2026-12-10",
  "title": "Check that the database can be restored to now", "when": "Every Monday", "for": ["S-04"],
  "without_it": "That no backup exists is found out at the moment a restore is needed.",
  "risk": "None: it only looks.", "by": "ops",
  "steps": [ { "where": "Operator's shell", "do": ["`aws rds describe-db-instances ... LatestRestorableTime`", "`date -u +%FT%TZ`"],
               "look": "The two times", "pass": "Less than 10 minutes apart", "else": "S-03 if the instance is not available." } ],
  "requirements": ["REQ-COM-007"], "basis": "The platform makes the backups; nobody is told when it stops."
}
```

## organisation.json

Roles (`key`, `name`, `who`, `duty`; one with `"leads": true`), `severities` (`key`, `name`,
`criteria`, `response`, `update`), `declare`, `escalation` (`to`, `when`, `how`), `comms`
(`audience`, `when`, `how`, `by`), `handoff`, and `unknown`: what happens when no scenario
is confirmed as the cause (`within`, `to`, `then`). Ask for it when the first failure is
written: a scenario names a grade, the role that does the steps and the role that is
called. It is required once a failure or a security incident is confirmed.

## security.json

`evidence` (`what`, `where`, `keep`) and `reports` (`to`, `within`, `by`, `how`, and the
basis of the time limit, or `decisions`). Required once a security incident is confirmed.
A legal time limit is confirmed by the customer's legal side, never written from memory.
