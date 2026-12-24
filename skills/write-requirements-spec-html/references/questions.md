# Step 5: where a statement comes from, and how a question is asked and kept

Read with step 5, and again whenever a question is registered, moved or settled.

## Contents

- Where a statement comes from
- Where open questions are kept
- Who a question goes to
- While a question is open

## Where a statement comes from

Everything the document states is either from the material or marked as not yet settled.
The places where that is recorded, and what the renderer does about each:

| What | Where its origin is recorded | When it is missing |
|---|---|---|
| A requirement | `history[].source`: the material and who entered it | error |
| An acceptance criterion from the requirement's material | a plain sentence in `acceptance` | (nothing to record) |
| An acceptance criterion the material does not give | `{ "text": "...", "proposed": true, "decision": "DEC-005" }`: the register item that asks whether it holds | error; shown with a "Proposed" mark; an agreed requirement cannot hold one |
| A quality that does not apply | `not_applicable[]`: `quality`, `reason`, `by`, `on` | error |
| That something is being decided | status `reviewing` together with a waiting item under `decisions` | `unreviewed` with a waiting item is an error; `reviewing` without one is a warning |

When the item behind a proposed criterion is settled, write the criterion as it was decided,
as a plain sentence, add a history entry citing the item, and remove the mark; the renderer
refuses a proposed criterion whose item is settled.

## Where open questions are kept

An open question is not written into the requirement. It is an item of the decision
register (`docs/decisions/`, the `track-decisions` skill), where the questions and proposals
of every document are kept under one numbering. When the project has no register yet,
create it with `track-decisions` first; without that skill, ask the user the question
directly and leave `decisions` out. Register the question there, with
`raised.doc` set to `requirements` and `where` the requirement id, and list its id on the
requirement:

```json
"decisions": ["DEC-004"]
```

The page then shows the question on the requirement, lists open questions by who they wait
on, and filters by it, reading the register. When the item is settled, record the result
in the requirement (its statement, acceptance or status, and a `history` entry whose source
cites the item), and list the requirement id in the item's `reflected_in`. Keep the id
under `decisions`, so the reader can find what was asked and answered.

The same holds for something you recommend that nobody asked for: register a proposal and,
when it is approved, write the requirement with the item as its source. A requirement is
never created from an unapproved proposal.

What follows says how to choose who is asked and how to word the question; it applies to
the item you register.

## Who a question goes to

The person you are talking to is often not the one who can answer. A question about what the
business needs has to go to the customer; a question about what the current system can do has
to go to whoever runs it. Sending a question to the wrong side gets a guess back, so every
open question names who it is waiting on, and that name comes from `stakeholders.json`.

Each entry there is a person or group and the kind of question they answer. Typical ones:

| Who | Ask them about |
|---|---|
| The customer, speaking for the end users | What is needed, how important it is, how they will judge it done |
| A specific customer department | Rules of their own work: legal, accounting, warehouse |
| The owner of the existing system | What the system and infrastructure can do, technical limits, cost |
| The development team | Feasibility and effort of what is asked |

Decide who a question goes to by what it asks, not by who raised it: "is phone login needed?"
is for the customer, "can our SMS service send login codes?" is for the system owner, and one
undecided requirement can carry both. Build the list with the user at the start (who decides
what on this project?), and when a question fits nobody on it, ask the user who should answer
before adding a name. If the user can answer on the spot, take the answer and record it; an
open question is only for what has to wait.

An open question is written **as a question**, one that the party can answer as it stands.
It carries its own detail: name what exactly is being asked, concretely enough that the
reader sees why this party is the one asked without being told. "Can we keep order records?"
does not show that; "If withdrawn members' orders are kept for 5 years, how will storage
capacity and data separation be handled?" plainly belongs to the system owner. Do not write a
statement or a state in its place: "they are checking internally" is not a question, it is
where things stand, and it goes into `progress` (see below), dated, with who said it. Do not
add a separate note explaining the question or justifying who is asked; if the question
needs one, rewrite the question. It must be answerable without this conversation: say what
has to be decided, between which options if there are options, and what depends on it.

When one thing needs answers from two parties, first check whether it is really two
questions. Usually it is: split it, one question per party, so that each can be closed when
its answer comes. Put several parties on one question only when the same question needs every
one of them to answer or agree, for example a retention period that legal must set and the
system owner must confirm is possible.

## While a question is open

The register item has its own short log, `progress`, for what happens before it is settled:
each entry has a `date` and a `note`. Requirement `history` is for changes to the
requirement; `progress` is for the question, so nothing has to change in the requirement
for a partial answer to be recorded.

- **One party answered, another still has to.** Add a progress entry with what they said, and
  remove their name from `waiting_on`. The question stays open under whoever is left.
- **The answer shows someone else also has to answer.** Add a progress entry, and add that
  name to `waiting_on`.
- **The party asked cannot answer, or says it is someone else's call.** Add a progress entry
  saying so, and replace the name in `waiting_on`, rewording the question if it was written
  for the old party. The entry is the record of why the question moved.
- **The answer is unclear or only partial.** Record what was said as a progress entry and
  leave `waiting_on` as it is. Do not treat a vague answer as a decision.

A question is closed only when nobody is left in `waiting_on` and the answer is clear. Then
settle the item in the register with its outcome, and write the result into the requirement
with a `history` entry whose `change` states what was decided and names the item, and whose
`source` is the material the answer came in. The register item keeps the question, the
answer and who gave it; the requirement's history says what changed because of it.
