---
name: extract-requirements
description: Brings a project that already exists into the requirements specification. Area by area, first settles what the business needs from the existing documents and the user (who does which work with it, what it is for, which rules it must keep), then reads the source code and records for each function which business requirement it serves, so that what is built without a known purpose and what is needed but not built both show. What is read from code is a finding, not an agreement, so it stays unreviewed until the user confirms it was meant, and what cannot be told becomes a question in the decision register. Works through the survey made by init-dev-docs. Use when the user wants to document a project that is already under way, turn existing code or documents into requirements, "reverse" requirements out of a codebase, or find what the documents do not cover yet. Not for a project with nothing built or written (discuss-requirements, write-requirements-spec-html).
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Requirements from an existing project

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

A project that is already under way has its requirements in three places: in the code, in
whatever was written down along the way, and in people's heads. This skill moves the first
two into the requirements specification and turns the third into questions.

It does not replace `write-requirements-spec-html`. That skill owns the format of a
requirement, the ids, the areas and the rendering; read it and follow it for everything
about how a requirement is written. This skill adds how to read an existing project and
how to keep track of what has been read.

## What code can and cannot tell you

Code says **what the system does**. It does not say why, who asked for it, or whether it
was meant. A limit of 3 attempts may be a rule the customer set, a guess by the developer,
or a leftover from a test. So:

- **What you read is a finding.** Write it as a requirement with status `unreviewed`. It
  moves on only when the user says it was meant, and then by the rules of the requirements
  skill (who agreed, on what basis).
- **Never invent the reason or the party.** `reason` comes from a document or from the
  user. When neither gives one, ask the user for that area; what they cannot say stays
  open.
- **When you cannot tell whether something was meant**, do not decide. Register a question
  (`track-decisions`): a magic number, a branch nothing reaches, code commented out, a
  TODO, a check that exists on one screen and not on its twin, a document and the code
  saying different things.
- **A document and the code disagree**: write neither as the requirement. Say both in the
  question and name the files.
- **A list of functions is not a requirements specification.** Functions are evidence for or
  against the business requirements; see the next section.

## Before you start

1. `docs/devdocs.json` must exist. If it does not, the project is not set up: use
   `init-dev-docs` first.
2. Look at the survey:

   ```bash
   python3 <skill-dir>/scripts/extract.py list
   ```

   `<skill-dir>` is the folder this file is in; run it from the project root. The list
   shows the items (folders and top-level documents) still to be looked at. If it says
   there is no survey on this machine (it is a private working file, so it does not travel
   with the repository), make one with `python3 <skill-dir>/../init-dev-docs/scripts/init.py survey` and then run
   `extract.py sync`, which marks what the requirements already cover.
   In a project with several repositories the one survey covers those that are checked out
   here (see `init-dev-docs`); their files are listed as `../<folder>/...`, and a requirement
   names them the same way. A repository that was reported as not checked out has not been
   read: do not write requirements for what it might contain.
3. Read the existing requirements, if there are any, and the waiting items of the decision
   register.

## The business comes first, the code second

What matters most in a requirements specification is what the business needs: who does
which work with this part of the system, what it is for, which rules of the business it has
to keep. None of that is in the code. Code gives a list of functions, fields and checks, and
a specification made only from it is an inventory of the software, not a statement of what
the customer needs. Left to itself, extraction produces exactly that inventory, because the
code is what is there to read.

So the order is fixed: **first the business requirements of the area, from documents and
from the user; then the code, to see which of them are built and what else is there.** The
business requirements are the frame; for every function read from code it is recorded which
of them it serves, or that its purpose is not known.

## One area at a time

Do not read the whole project in one go; what comes out is shallow and cannot be checked.
Agree with the user which area to take (members, orders, billing), pick the survey items
that belong to it, and finish that area before starting the next.

### 1. What the area is for: the business requirements

**From documents.** Read what was written about the area before or beside the code: issues
and planning notes, the product description, sales and proposal material, manuals for the
people who operate it, documents kept in the history of version control when the project's
own were removed. They say what was intended, which code cannot. Treat them as the
requirements skill treats any material: a source of kind `document`, with the path as its
`ref`. Note how old each is; a specification written before the build may have been
overtaken. Sales and product material counts: what the product promises a customer is a
business requirement.

**From the user.** Then ask, before reading any code, as one short round sized by the rules
of step 4:

- who works with this area, and what work they do with it (their day, not the screens),
- what it is for: what was hard, slow or impossible without it, what it replaces,
- which rules of the business it has to keep whatever the software looks like (an order
  number is never reused; an order paid by invoice is reported separately),
- how they would tell that it does its job.

If the user cannot say, ask who can and register the question; do not fill the gap from the
code.

**Write them down as candidates of category `business`**: the goal or rule, the actor, and
the reason, each with its document or interview source. A handful for an area is normal;
thirty is a sign that functions have crept in. They are shown to the user first in step 4.

### 2. Read the code for behaviour

Look where behaviour that someone could observe is decided, and skip the plumbing:

| Look at | It tells you |
|---|---|
| Routes, controllers, handlers, commands, screens and their forms | What each kind of user can do |
| Validation and checks | The rules: required, limits, formats, allowed values |
| States and the code that changes them | What may happen when, and what may not |
| Permission and role checks | Who may do it |
| Scheduled jobs and event handlers | What the system does on its own, and when |
| Calls to other systems | The interfaces and what is exchanged |
| Messages shown to the user and error cases | What happens when it goes wrong |
| Tests | Behaviour somebody cared enough about to pin down |
| The schema and its constraints | What must always be true of the data |

Read the files; do not infer behaviour from file names.

```bash
python3 <skill-dir>/scripts/extract.py files S-007
```

lists the files of an item with the one-line descriptions from the survey, and shows which
are not accounted for yet. Read every one of them. The descriptions tell you where to
start; they are not a substitute for reading.

**Keep each item in a context of its own.** An area with several items is more than one
agent reads attentively. When the tool has subagents, ask for one per item ("one subagent
per survey item, four at a time"), each told to read the item's files in full and write what
it found to `.ai/tmp/survey/work/<item id>.candidates.md`: every behaviour with the file
and place it was read from, and everything whose intent is unclear. Write the requirements
yourself, from those files, so that duplicates across items are merged in one place. A
candidates file is removed by `extract.py mark` when its item is marked done or excluded:
mark an item as soon as its requirements are written, and its notes go with it. A script
or a draft of your own that you made on the way goes into the same folder and is removed
by you once its result is in the requirements. Tell the
user beforehand how many workers that is and on which model; the model is the user's choice. Start at most four
together and the next ones as those finish: many at once can exhaust the memory of the
user's computer. When
the tool has no subagents, take one item at a time and write its candidates file before
opening the next.

### 3. Write the candidates, each with the business requirement it serves

Every candidate read from code answers "which business requirement is this for?":

When you tell the user about this, say it in the plain words of their language: this function
"is for", "belongs to" or "serves" that requirement. Do not carry over a figure of speech
from these instructions word for word.

- **It serves one**: record it on the business requirement, which `depends` on it (`related`
  with relation `depends`: the goal cannot be met without the function). The business
  requirement then lists the functions that serve it.
- **It serves none you know**: do not invent a purpose and do not drop it. It goes in a
  group of its own, "built, purpose not known", and the user is asked what it is for. The
  answer is a new business requirement, an existing one, or "an accident of the code".
- **A business requirement nothing serves**: `built.state` is `not_built`. This is the most
  useful finding of all: something the business needs that the system does not do.

Plumbing every system has (pagination, sorting a list, a required field) is not recorded
separately: it belongs to the function it is part of, as an acceptance criterion or not at
all.

This step drafts: the candidates are worked out here and shown to the user in step 4. The
requirement files are written in step 5, and a candidate the user calls an accident of the
code is not written at all.

A requirement is something an actor needs or a rule that must hold, stated so that the
customer could read it. It is not a description of the code.

- "`OrderService.cancel()` throws `TooLateException` after 3600 s" is the finding.
- "Member must be able to cancel their own order within 1 hour after payment." is the
  requirement. The path goes into the source, the mechanism stays out.

For each candidate:

- **Source**: a history entry with a source of kind `implementation` for what was read
  from code, `document` for what was read from a document; `label` names the file and the
  day you read it, `ref` is the path. A requirement found in both gets both.
- **`built`**: `state` is `built`, `partial` (some of what the document asks is in the
  code) or `not_built` (asked for in a document, not found in the code); `checked` is
  today; `refs` are the files it is implemented in.
- **`by`** of every entry: the person you are working for in this session (`devdocs.py who` of the
  find-dev-docs skill prints the name), never the name of an AI tool. What was read from code
  was read in their session; what they answered is theirs.
- **Status**: `unreviewed`.
- **Acceptance**: write what the code or its tests show to be checked, as the outcome a
  person would see. Leave it empty rather than make one up.
- One requirement per need, merged with an existing requirement when it is the same; the
  requirements skill's rules on duplicates and conflicts apply.

Do not copy secrets or personal data out of code, configuration or sample data into any
document: no keys, passwords, tokens, real names, addresses or account numbers.

### 4. Go through them with the user

Show the **business requirements first**, on their own, one area at a time. This is the
part the user has to read attentively, so each one is given whole, not as a row of a table
with a count beside it:

- the statement, and who it is for,
- **why**: the reason, and where it comes from (which document, which answer of the user).
  A business requirement shown without its reason cannot be judged,
- what is built for it, in a phrase, and **what is missing, by name**. "Partly built" says
  nothing; "placing and cancelling an order are built, changing the delivery address is not" does,
- what you are unsure of: where you inferred, where two sources pull apart, where the
  wording could mean two things.

**A draft is put up for reading, not for a vote.** Do not ask "A: agree as shown, B: there is
something to change": that is yes or no with letters on it, and it asks the user to approve
several statements at once without anything to weigh. Say instead what you need from them:
the specific points you are unsure of, each as a real question (see below), and then "tell
me what is wrong or missing in the rest". Silence about the rest is not agreement: what the
user did not speak to stays `unreviewed`.

Do not mix areas in one round. The business requirements of the order area, of the
member area and of the product as a whole are three readings, not one message.

Then the functions, grouped by the business requirement they serve, with "built, purpose
not known" as the last group: the statement, where it was read from, built or not. Ask, for
the area as a whole and not item by item unless they want to:

- which of these were meant, and on whose word,
- which are accidents or leftovers (these are not requirements; if the code should change,
  that is an issue for the user to raise, not a requirement),
- what the system should do that is missing from the list.

Only what the user confirms moves past `unreviewed`. What they do not know becomes a
question in the register, waiting on whoever does know.

**The document does not wait for the questions.** As soon as the user has said which
candidates are accidents and what is missing, write the rest (step 5): every requirement as
the code behaves, `unreviewed`, with the open point registered and named in it. The user
then has a document to read while the questions are answered, and each answer changes the
requirement it concerns and its status, with a history entry saying on whose word. Do not
hold the whole area back until the last question is settled. Only a candidate the user calls
an accident is left unwritten.

**Reading and asking are two different turns.** Do not send one long message with the draft
and the questions spread through it: the user has to read a hundred lines, keep four
questions in mind and scroll back to answer them. Instead:

1. **What is to be read goes into the document.** Write the business requirements as
   `unreviewed` requirements and render (step 5 allows this from the start), then tell the
   user in a few lines where the page is and what is in it: how many, which are not built,
   and how many points you want to ask about. A long draft pasted into the chat is read once
   and lost; the page stays.
2. **Then ask, one question at a time**, and wait for the answer before the next. When the
   tool has a way to put a question with answers to pick from (`AskUserQuestion` in Claude Code, `ask_user` in Gemini CLI, `request_user_input` in Codex where the mode offers it, the question dialog of Antigravity), use it: the user picks instead of typing "1A, 2B", and can still write
   something else. Give each option a short name and, in its description, what follows from
   it; put the context in the question or just before it. Look at the tools you have rather than at the name of the product: the
   dialog may be switched off or bound to a mode. Without it, one question per message, in
   the same form.
3. Several questions together only when the user asked for that, or when they are so light
   and so alike that one glance answers them all (three flags of the same kind); with the
   question tool, at most what it shows on one screen.

An area read from code throws up many open points. Go by their weight:

- **A question that needs thought is asked alone.** One where the sources contradict each
  other, where the answer changes several requirements, or where the user has to weigh
  consequences: one message, one question. Give what each source says, what the code does
  today, the answers to choose from (A, B, ...) with what follows from each, and which you
  would take and why, so that the user can decide without looking anything up.
- **A question carries its own context.** Right with the question, in two or three lines:
  what it is about, why it has to be decided (what was found, where the sources differ),
  and what depends on the answer. A number that points into a table further up is not
  context; the user should not have to scroll and reconstruct what is being asked.
- **The answers offered differ in substance.** Each is something that could be done or
  could be true, with what follows from it. "As shown" against "something else", or
  "agree" against "change", is not a choice. If you cannot name two answers that differ in
  substance, it is not a choice question: ask it openly, or do not ask it.
- **Put every question as a choice between named answers (A, B, C), not as yes or no.**
  "Should a member who left keep their member number? yes/no" hides what "no" means. Write the
  answers out: "A: the number stays taken for good (as it is now). B: the number can be given to
  a new member." Say which one is today's behaviour and which you would take. The user
  answers "1A, 2B", and the answer is unambiguous when read again later. A question whose
  answer is a fact (a name, a number, a date) is asked as it is.
- **Order**: first what blocks writing (the contradictions), then the rest by how much depends
  on it.
- **Not asked, registered**: what does not block writing and the user need not settle today.
  The requirement is written as the code behaves, `unreviewed`, and the point goes into the
  register as a waiting question. Say in one line how many went there and that they can be
  answered any time.
- **Not asked at all**: what the conversation or the project facts already answer (who
  decides in a project of one, for example). Take it from there.

If the user says the questions are too many or too heavy, ask fewer at a time from then on.

The list of candidates is long as well. Show it grouped by subject, and ask only for the
exceptions: "everything is as meant except ..." is a complete answer.

### 5. Write, render, and mark

Write the requirement files and render with the requirements skill, at the point named in
step 4 and again after each round of answers. Tell the user each time where the HTML is. Then mark each survey
item of the area:

```bash
python3 <skill-dir>/scripts/extract.py mark S-007 --done REQ-MEM-001 REQ-MEM-002
python3 <skill-dir>/scripts/extract.py mark S-001 --excluded --reason "Build configuration only"
python3 <skill-dir>/scripts/extract.py mark S-008 --asked DEC-014
```

- `--done`: everything in the item that could be a requirement has been taken. Name the
  requirements. **The command checks this file by file** and refuses while a file of the
  item is named by no requirement and excluded by nothing; it lists those files. A
  requirement names the files themselves: a folder among its `built.refs` accounts for
  none of the files in it. For each,
  either it belongs to a requirement (add it to that requirement's `built.refs` or name it
  as a source), or you read it and it holds nothing to take:

  ```bash
  python3 <skill-dir>/scripts/extract.py nothing src/member/util/date.ts --reason "Date formatting helper, no behaviour of its own"
  ```

  Do this only for files you have read. The check catches a file that was skipped; it
  cannot catch a behaviour overlooked inside a file that was read, which is why the user
  goes through the list of each area.
- `--excluded`: the item holds nothing the documents could be based on. The reason is
  required, and the path is also written to `not_a_source` in `docs/devdocs.json`, which
  is committed, because that judgment has to outlast the survey.
- `--asked`: the item cannot be finished until a question is answered.

Tell the user what was written, what is open and with whom, and which area you would take
next.

## When the survey is done

```bash
python3 <skill-dir>/scripts/extract.py finish
```

When nothing is left to look at and nothing waits, tell the user that the project has been
brought in and that the survey can go. It is a working file: everything worth keeping is
by now in the requirements (which name their files), in the register, and in
`not_a_source`. Delete it only when they agree:

```bash
python3 <skill-dir>/scripts/extract.py finish --delete
```

## Later: what the documents do not cover

The project keeps changing after it has been brought in. No survey is needed to see what
was added since:

```bash
python3 <skill-dir>/scripts/extract.py uncovered
```

It lists, by folder, the files that no requirement names and that `not_a_source` does not
exclude. A new folder there is either a new area to bring in, a change to an existing
requirement (add the file to its `built.refs`), or something to exclude.

## What not to do

- Do not mark a requirement read from code as agreed, and do not write a reason nobody gave.
- Do not settle a disagreement between a document and the code yourself.
- Do not describe classes, tables or endpoints as requirements. A design that exists is
  recorded by the design skills, afterwards.
- Do not change the code, and do not "fix" what looks wrong in it.
- Do not delete the survey without the user's agreement, and do not commit it.
- Do not commit or push.
