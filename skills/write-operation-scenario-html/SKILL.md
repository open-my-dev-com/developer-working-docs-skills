---
name: write-operation-scenario-html
description: Writes the operation scenarios of a system together with the user, under docs/design/operation/, on top of the environment design. A scenario is a situation of running the system that the user decided is worth writing down, something that fails, a security incident, or work that is done regularly. Which scenarios exist is settled in conversation; the environment design only suggests what to ask about. Each scenario is a document of its own and goes from candidate to draft to confirmed by the user. A failure says how its cause is confirmed before anything is repaired, what the response risks, and steps that are done when a named value passes a stated test. Renders an index with a page for finding the cause. Use for operation scenarios, failure scenarios, an incident response procedure, runbooks and playbooks, a restore or disaster recovery procedure, a security incident procedure, routine maintenance procedures, or when the user says "what do we do if" about a system that is built or about to go live.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Operation scenarios

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

The environment design says how the system is built. An operation scenario says what is
done in one situation of running it: "if this happens after we built it, we do that", or
"every quarter we do this, because otherwise that happens".

Nobody can list the right scenarios for a system from its design alone. Which situations
are worth writing down, how serious each is and what is acceptable are things the people
who will run the system know and decide. **This skill is a conversation**: you suggest,
ask, and write down what the user decides, one scenario at a time.

## Four rules

1. **The user decides which scenarios exist.** Suggest from the environment design and
   from what such systems commonly meet, as questions: "what about this?". Do not write a
   scenario the user has not agreed is worth writing, and do not fill a list to look
   complete. A scenario you only thought of is a candidate until the user takes it up.
2. **One scenario at a time, with the user.** A scenario is written as a draft through
   questions, shown, corrected, and confirmed by the user. Do not write ten responses
   ahead of the conversation.
3. **The cause is confirmed before anything is repaired.** A failure has one cause, and
   checks that only look show that this, and not something else, is what happened. "There
   was a release an hour ago" is not a cause. When no scenario is confirmed, nothing is
   restarted, taken back or changed on a guess: somebody is called.
4. **A step is done when a named value passes a stated test.** The command, the value
   that is looked at, what it must be, and what is done when it is not. "The tasks become
   healthy" is not a test; "two entries, both `healthy`" is.

## What it rests on

- **The environment design** (`docs/design/environment/`) is required. Nothing is copied
  from it: a resource is named by its key, a release is taken back by the rollback written
  there, a build step is referred to by its id.
- **The requirements** and **the decision register**.

## Starting the conversation

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/operation --suggest
```

lists what the environment design suggests asking about and no scenario mentions yet: an
alarm (what does it mean when it fires?), a backup (how is it used when it is needed?),
groups of resources (what happens when one fails or is changed wrongly?). Use it as an
agenda, not as a checklist to complete:

- Ask the user first what they worry about, and what went wrong in systems they ran
  before. Their own scenarios come first.
- Then offer the suggestions one at a time, each as a question with your reason.
- For each, the user says one of: write it now; keep it as a candidate; not prepared for
  (with the reason, as a scenario with `"status": "accepted"`); no scenario needed
  (`skipped` in `project.json`, so that it is not suggested again).

See `references/questions.md` for what to ask.

## The states of a scenario

| `status` | Meaning | What it needs |
|---|---|---|
| `candidate` | Raised, not taken up yet | A title; `raised` (who, when, why) helps |
| `draft` | Being written with the user | Anything; the document lists what is still missing |
| `confirmed` | The user confirmed it | Everything below, `confirmed_by`, `confirmed_on`, and no open decision |
| `accepted` | Decided not to prepare for it | `accepted`: `reason`, and `by` and `on` or `decisions` |

Only the user confirms. `--todo` lists what each draft still lacks.

## Kinds of scenario

- **`failure`**: something stops, is slow, is changed wrongly, is lost or damaged.
- **`security`**: data or a credential may be in the wrong hands. Evidence is kept before
  anything is repaired; the first step has `"evidence": true`.
- **`routine`**: work that is done regularly or on an occasion. It exists because of what
  happens when it is not done (`without_it`), and often for another scenario (`for`): it
  prevents it, lets it be noticed, or keeps its response working.

How routine work is scheduled, who is reminded, whether it was done, and the record of
incidents are not written here. They belong to the tools of the team.

## The source

`docs/design/operation/source/`. Only the source is edited.

**Before you write or change a file of the source, read `references/source.md`**: every field of `project.json`, of a
scenario (a failure, and routine work), of `organisation.json` and of `security.json`, with an example of each.
Do not write a field from memory.

## Render

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/operation            # the index and one document per written scenario
python3 <skill-dir>/scripts/render_spec.py docs/design/operation --check    # validate only
python3 <skill-dir>/scripts/render_spec.py docs/design/operation --suggest  # what could still be talked about
python3 <skill-dir>/scripts/render_spec.py docs/design/operation --todo     # what each draft still lacks
python3 <skill-dir>/scripts/render_spec.py docs/design/operation --next-id
```

Python 3, standard library only. It writes:

- `operation.html`, `operation.md`: the scenarios by kind with their state, the page
  **Finding the cause** (for everything that can be noticed, the scenarios it can mean and
  what tells them apart, built from the scenarios), the organisation, and what has not been
  talked about yet.
- `scenario/S-01/S-01.html`, `S-01.md`: one self-contained document per draft or confirmed
  scenario.

It refuses a confirmed scenario that lacks something, a pointer to something that does not
exist, an acceptance without who and when, a secret written out, a test dated in the
future, and a paragraph over 300 characters (a command alone on a line may be longer). It
never refuses because a resource has no scenario.

Read the page for finding the cause as the person on duty would: if two scenarios cannot
be told apart by their checks, ask the user what tells them apart.

## Written to be read

- One statement per entry; particulars one by one.
- A command stands on its own line, written out in full.
- A check or a step names the value: which field of the output, which item of the screen.
- Say a thing once: shared steps are a block, the rollback of a release stays in the
  environment design.
- An id of another document is never left alone. The renderer writes the name with the id
  in brackets, "Cancel an order (REQ-ORD-002)", for a requirement or a register item it
  can read, in running text as well. Write only the id in the source; do not type the name
  beside it, it would go stale.

## When something changes

- **The environment design**: run `--suggest`; new alarms, backups and resources appear as
  things to ask about. A resource that was removed is an error where it is still named.
- **A requirement**: find where it is met (`devdocs.py impact REQ-...` of `find-dev-docs`),
  take the scenario back to `draft`, change it with the user, and have it confirmed again.
- **Whenever a scenario is confirmed**, the first time too, run `devdocs.py seen operation`
  when `find-dev-docs` is available: it records which state of each requirement the
  scenarios were confirmed against, so that a later change of a requirement shows up.
- **After a real incident**: the scenario that did not work goes back to `draft`.

Record changes in `history`.

## Language

Write the source in the language the user works in. Labels exist for `en`, `ko`, `ja`.
Commands, keys and ids stay as they are.

## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats;
this document is the kind `operation`). When a writing process applies, write and confirm
the source here as always, then make the customer's document by following that
`process.md`. When the customer has a format and no process exists yet, run
`adopt-company-format` first. With no company format, the document rendered here is the
deliverable.

## What not to do

- Do not decide for the user which scenarios exist, and do not write scenarios to cover
  every resource.
- Do not confirm a scenario yourself.
- Do not write a response that starts repairing before the cause is confirmed.
- Do not write a scenario with several causes, or a check that changes something.
- Do not accept a risk for the user.
- Do not write a legal time limit, a recovery objective or a command from memory. A
  command comes from the environment design, from the platform's current documentation
  (say where it was read), or from the user who ran it.
- Do not add schedules, reminders, logs of work done or records of incidents.
- Do not write a secret. Say where it is kept.
- Do not commit or push; that is the user's.
