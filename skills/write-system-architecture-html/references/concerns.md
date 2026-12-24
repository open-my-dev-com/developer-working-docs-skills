# Step 7: concerns.json

The fixed lists of security and operations topics, how each is answered, and how an environment that differs is recorded. Read it before you write or change `concerns.json`.

## 7. Security and operations

`concerns.json` holds two lists of topics. The lists are fixed, so that nothing is
forgotten; the answers are not. For each topic, ask, then record one of:

- `"status": "decided"` with `how` (what is done, in a sentence a newcomer understands) and
  the `requirements` it rests on. A topic no requirement covers is never `decided`: it is
  a proposal or a question. Do not cite a loosely related requirement to fill it;
- `"status": "not_needed"` with `reason` and `approved_by`: leaving something out is a
  decision too, and the user makes it;
- no status, with `how` and a waiting proposal of the register under `decisions`: your
  recommendation, waiting;
- no status, with a waiting question of the register under `decisions`.

```json
{ "security": [
    { "topic": "authentication", "status": "decided",
      "how": "Email address and password. Passwords are stored only as Argon2id hashes.",
      "requirements": ["REQ-MEM-001", "REQ-COM-002"] },
    { "topic": "audit_log", "decisions": ["DEC-008"] } ],
  "operations": [
    { "topic": "backup", "status": "decided", "how": "Automatic daily backup of the database, kept 7 days.", "requirements": ["REQ-COM-009"], "decisions": ["DEC-003"] },
    { "topic": "maintenance", "status": "not_needed",
      "reason": "No operating system to patch: the application runs on a managed container service.",
      "approved_by": "Park (customer, project owner)", "requirements": ["REQ-COM-008"], "decisions": ["DEC-001"] } ] }
```

Security topics: `authentication`, `authorization`, `transport_encryption`,
`storage_encryption`, `secrets`, `network_access`, `admin_access`, `audit_log`,
`vulnerabilities`, `personal_data`.

Operations topics: `deployment`, `configuration` (how servers and settings are created and
kept alike), `scaling`, `backup`, `recovery`, `logging`, `monitoring`, `error_tracking`,
`alerting`, `incident_response`, `maintenance`.

### Where an environment differs

A topic has one answer, which holds for every environment. Where an environment is handled
differently, say so under `except`, by environment key, and only there:

```json
{ "topic": "backup", "status": "decided", "how": "Automatic daily backup of the database, kept 7 days.",
  "requirements": ["REQ-COM-009"], "decisions": ["DEC-003"],
  "except": {
    "stg": { "how": "Kept 1 day." },
    "dev": { "status": "not_needed", "reason": "Only test data, recreated from a script.",
             "approved_by": "Park (customer, project owner)" } } }
```

An exception gives `how` it differs, or leaves the topic out there (`not_needed` with
`reason` and `approved_by`), or lists a waiting question of the register under `decisions`. For each topic ask once whether
any environment should differ; backup, recovery, capacity, alerts, who answers an alarm and
administrator access are the usual ones. Do not repeat the same answer for every
environment.

The document shows the question behind each topic. A topic with no entry is shown as not
settled; that is a warning while the design is a draft and an error when it is confirmed.
The larger choices among these (how users sign in, how it is backed up, which monitoring
tool) have options and cost: register a proposal and list its id here.
