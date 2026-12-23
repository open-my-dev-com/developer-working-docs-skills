---
name: track-decisions
description: Keeps one register of everything in the project that waits for someone's decision or answer, proposals and open questions alike, under one numbering (DEC-001), with who has to answer, what was decided, by whom, where that is recorded and which requirement now carries it. One source file per item under docs/decisions/source, rendered to HTML and Markdown that list what is waiting by the person to ask. Use whenever a proposal needs the user's or the customer's approval, a question comes up that nobody present can answer, an answer or a decision arrives for a registered item, the user wants to see what waits, or the user wants to answer the waiting items on the decisions page itself or says they have answered there and the answers should be applied. The requirements, process, database and architecture skills refer to items here instead of keeping their own. Not for writing the requirement that results.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Decisions needed

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

During requirements and design, two kinds of thing keep coming up that the work cannot
settle by itself:

- a **proposal**: you recommend something nobody asked for, and someone has to approve it;
- a **question**: something only someone else knows or can decide.

Both wait for a person, both end in a decision, and both then change the documents. They
are kept in one place, `docs/decisions/source/`, one file per item, numbered `DEC-001`,
`DEC-002`, ... across the whole project. The other documents point to the item by its id
and hold nothing else about it.

```
proposal or question (DEC-012, waiting)
   → the person asked decides or answers       (outcome recorded here, with where it was said)
   → the requirement is written or changed     (write-requirements-spec-html; the id is listed here)
   → the designs follow the requirement        (process, database, architecture cite the REQ id)
```

A rejected proposal stays in the register, so that it is not proposed again and the reason
can be found.

## When to add an item

- You are about to put something into a design that no requirement asks for. Add a
  proposal, and mark the thing in the design with the item's id.
- The user cannot answer something on the spot and has to check with someone. Add a
  question.
- A technology the customer named raises a concern when you look at it. Add a proposal
  for the alternative.
- A choice has real alternatives and someone must pick (where it runs, how users sign in).
  Add a proposal with the options compared.
- You are about to tell the user that something is open, undecided, to be settled later,
  or waiting for someone, in whatever words. Add the item first, in the same turn, and say
  its id when you say it ("still open: DEC-031, which shelf label is printed"). What is
  called open in the conversation and is not in the register is forgotten when the session
  ends, and the user finds nothing where they were told to look. The same holds for a
  summary at the end of a piece of work: every point under "open" or "to decide" carries
  the id of its item.

Do not add an item for what the user can answer right now: ask, and record the answer in
the discussion. Do not add one for something already decided: that is a requirement.

An item is one question that the project has to settle and that only a person can settle.
What follows from that:

- **One matter to an item.** Never a list of values with "approve these". A dozen values
  in one item cannot be answered: most of them you can set from the requirements, and the
  few that needed a person are lost among the rest. Set what the requirements settle,
  write it into the design, and add one item for each matter that is left.
- **Not what a requirement already answers.** That is designed, not asked.
- **Not what differs from person to person or from computer to computer.** Which name
  someone signs with, which account, a setting of their own tool: each person sets it for
  themselves. Asked as an item it gets one answer, and everyone else then works with the
  answer of one person.
- **No name of a person and nothing personal in an item**, beyond who has to answer and
  who decided. Write the role ("each developer") where a text needs someone.
Before adding, look for an existing item on the same matter (`--waiting`, or the
`find-dev-docs` skill) and extend it instead of opening a second one.

## Writing an item

On first use in a project create `docs/decisions/source/project.json` (described under
`project.json` below); `--next-id` needs it. Get the id with `--next-id`. A new item goes
in `docs/decisions/source/waiting/<id>.json`.

```
docs/decisions/
├── decisions.html, decisions.md      generated
└── source/                           the only place to edit
    ├── project.json
    ├── waiting/                      what waits for someone now
    │   └── DEC-004.json
    └── settled/
        └── 2026-12/                  closed in that month: approved, answered, rejected, withdrawn
            └── DEC-001.json
```

The folder follows the status. After settling or withdrawing an item, run the renderer with
`--tidy`; it moves the file. Everything refers to an item by its id, never by its path, so
moving it breaks nothing.

### A question

```json
{ "id": "DEC-004", "kind": "question", "status": "waiting",
  "title": "Stock on the shelf is less than the order",
  "question": "When the stock on the shelf is less than the order says, who tells the member, and is the rest of the order still shipped?",
  "context": "The order process (BP-ORD-004, step 2) assumes the shelf holds what the stock list says. The warehouse team said in the meeting of 2026-12-08 that counts are off for about one order in fifty. Nothing agreed so far says what happens then. Until this is answered the step is drawn as if stock were always there, and REQ-ORD-006 (partial shipment) cannot be written.",
  "options": [
    { "name": "Ship what is there, tell the member", "pros": ["The member gets most of the order on time."],
      "cons": ["Two parcels for one order: shipping is paid twice.", "The shop needs a way to refund or re-send the rest."] },
    { "name": "Hold the whole order until stock is back", "pros": ["One parcel, no partial refund."],
      "cons": ["The member waits without knowing how long.", "Someone has to watch held orders."] } ],
  "recommended": "Ship what is there, tell the member",
  "reason": "The customer's complaint statistics name late delivery first; a held order is late by definition.",
  "waiting_on": ["Customer: warehouse team", "Customer: purchasing team"],
  "raised": { "on": "2026-12-08", "by": "Kim", "doc": "process", "where": "BP-ORD-004 2",
              "source": { "kind": "interview", "label": "Conversation with Kim, 2026-12-08" } } }
```

**The item has to stand without the conversation it came from.** Whoever answers opens the
register days later, or was never in the conversation. If they have to ask "why is this a
question at all?" or "what happens if I say A?", the item is not finished. What you
explained to the user when the question came up belongs in the item, not only in the chat.

- `question`: one question that can be answered as it stands, with the detail inside it.
  "Stock mismatch to be checked" is not a question. If there are two unrelated questions,
  make two items; if one cannot be answered without the other, keep them together.
- `context`: why this is a question. **Write it as a list of short statements, one fact
  each, one sentence each**, so that the person who answers takes it in at a glance and does
  not have to read a paragraph to find the point:

  ```json
  "context": [
    "REQ-ORD-004 says an order can be cancelled until it is shipped.",
    "The code also lets a shipped order be cancelled (issue 212).",
    "Today support cancels shipped orders by hand, about ten a week.",
    "The cancel screen (SCR-ORD-030) cannot be designed until this is answered."
  ]
  ```

  In this order where it applies: what is known and from where; where the sources stop or
  contradict each other (name them: the issue says this, the code does that); how it works
  today or what was assumed meanwhile; what cannot be written or built until it is answered
  (name the requirement, the step, the screen). Four or five statements are enough; what
  does not help to answer is left out. **Give what the answer depends on.** When the right
  option turns on a fact (which other failures can happen here, how often, what it costs),
  find the fact before asking and state it; a user who has to ask "when else does this
  happen?" was sent a question too early. Use the word the user uses for a thing, and where
  the documents have another name for it, give both once ("the delivery note (the shipping slip in the code)"). A text with line breaks is read the same way, one
  statement per line. A question without `context` gets a warning from the renderer, and so
  does a statement too long to take in at a glance.
- `options`: when the answer is a choice, the choices, each with what follows from it
  (`pros`, `cons`), exactly as for a proposal. "As it is now" is an option when the thing
  exists. Write a question that could be answered with yes or no as a choice between two
  named answers instead: "yes" and "no" do not say what they mean when the item is read
  again later, and the name of an option does. When you put the item to the user, offer the
  options as A, B, C. The options differ in substance: "leave it" against "change it" names
  no option until it says what the change is. Leave them out only for a question whose answer is a fact (a name, a number, a
  date) and not a choice.
- `recommended` and `reason`: which answer you would give and why, when you have a view.
  Say so plainly; the person can still answer otherwise. Do not recommend when you have no
  ground for it.
- `title`: a few words naming the matter, for lists: what is asked or proposed ("Stock short at picking"), not the step, screen or requirement it came up at. Two items never share a title.
- `waiting_on`: who has to answer, as specifically as is known (a team, a role, a name).
  Ask the user who that is when it is not clear. Use the same wording for the same party
  every time; the document groups by it. When the requirements have a `stakeholders.json`,
  use the names in it.
- `needed_by`: optional. When the answer is needed and why: `{ "on": "2026-12-20", "because":
  "W-5-1 cannot start without the payment provider" }`. Write it only when something real
  depends on the date (a task of the plan, a milestone, another party's deadline); do not
  invent urgency. An item whose day has passed is marked overdue, and the page can list the
  waiting items by this day, the earliest first.
- `raised`: when, by whom, in which document (`requirements`, `process`, `architecture`,
  `database`, `plan`, `ui`, `screen`, `environment`, `operation`, `api`, `codes`, `rules`, `discussion`, `test`, `other`) and `where` in it (an id, a step, a component),
  and the `source` where it came up.

### A proposal

```json
{ "id": "DEC-002", "kind": "proposal", "status": "waiting",
  "title": "Server language: Java 21 instead of the in-house Java 8",
  "summary": "The in-house standard says Java 8. Current frameworks no longer run on it, so we propose Java 21 for this system.",
  "context": "REQ-COM-005 says server applications are written in Java 8. Spring Boot 3 and later need Java 17 or later.",
  "options": [
    { "name": "Java 8", "pros": ["Matches the customer's other systems."],
      "cons": ["Frameworks that still run on it get no free security updates."],
      "cost": "A paid support contract for the framework", "operations": "Same as today" },
    { "name": "Java 21", "pros": ["Runs current frameworks, with free security updates."],
      "cons": ["Differs from the in-house standard."], "cost": "None extra", "operations": "One new runtime to learn" } ],
  "recommended": "Java 21",
  "reason": "The system is new and will run for years; starting on a version already out of free support adds cost every year.",
  "checked": [ { "what": "Java version Spring Boot 3 needs", "ref": "https://docs.spring.io/spring-boot/system-requirements.html", "on": "2026-12-01" } ],
  "waiting_on": ["Customer: information systems team"],
  "raised": { "on": "2026-12-02", "by": "Kim", "doc": "architecture", "where": "component: Shop API",
              "source": { "kind": "interview", "label": "Conversation with Kim, 2026-12-02" } } }
```

- `summary`: what is proposed, in two or three sentences a person outside IT understands.
  This is what the approver reads first.
- `context`: the situation that makes it a matter at all.
- `options`: when there are real alternatives, at least two, each with what it gains
  (`pros`) and what it costs or risks (`cons`), and where it matters `cost` and
  `operations` (the work to run it). An option with no drawback has not been looked at. A
  small proposal with no real alternative (add a creation date to a table) has no options.
- `recommended` and `reason`: which one you recommend and why, for this situation.
- `checked`: what you looked up and where and when (versions, prices, support dates).
  Never from memory.

## When an answer comes

Only the person asked can settle an item. Never fill in an outcome from what seems likely.

```json
"status": "approved",
"outcome": { "decided": "Go with Fargate. We do not want to look after servers.",
             "option": "Amazon ECS on Fargate",
             "by": "Park (customer, project owner)", "on": "2026-12-02",
             "source": { "kind": "meeting", "label": "Weekly meeting, 2026-12-02", "ref": "docs/meetings/2026-12-02-weekly.md" } },
"reflected_in": ["REQ-COM-008"]
```

1. Set `status`: a proposal becomes `approved` or `rejected`; a question becomes `answered`.
2. Write `outcome`: `decided` in their words as far as possible, `by`, `on`, and the
   `source` where it was said (`kind` is `meeting`, `document`, `issue`, `email`, `chat`,
   `web`, `interview` or `verbal`; give `ref` when there is a file or link; for something in
   one of the team's tools, in the form the working rules give for that tool:
   `python3 <skill-dir>/../define-working-rules/scripts/rules.py cite <tool>`). For a proposal with
   options, `option` names the one chosen, which need not be the one recommended.
3. Remove `waiting_on`.
4. Have the result written into the requirements with `write-requirements-spec-html`: a new
   requirement, or a change to one, whose history cites this item. List the ids in
   `reflected_in`. When no requirement is needed (the answer only confirmed what is already
   written, or the proposal was rejected), say why in `no_requirement`.
   The renderer checks the claim: each requirement listed must exist and name
   this item (normally in the history entry that made the change, as `DEC-012`). So write
   the requirement first and list it here afterwards.
   An item raised in the rules (`raised.doc` is `rules`) is carried to the rules instead:
   each rule it covers gets `agreed` with who answered and when, or is taken out or
   rewritten as decided, and `no_requirement` says that it is a rule of the team.
5. Update the designs that pointed to the item: they now cite the requirement, and the
   proposed mark or the question comes off.

### Answers given on the page

The user can answer waiting items on the decisions page itself, instead of telling you in
the chat. A page opened as a file cannot write anything, so a small server on the user's
own computer takes the answers:

```bash
python3 <skill-dir>/scripts/answer_server.py start      # prints the address to open; stops by itself when not used
```

An item answered on the page is marked "answered, not applied yet" wherever the page lists
it, and the page counts how many were answered; it stays under Waiting until you apply it.

Start it when the user wants to answer on the page (in the background, if your tool can),
and give them the address it prints. They can also run the line themselves in a terminal.
Opened through that address, every waiting item shows its options to pick from, one more
choice for an answer of the user's own ("none of these"), and a field in which that answer
or a remark is written. Saving changes nothing in the register: the answers are kept
in `.ai/tmp/answers/answers.json`, which is never committed, until you apply them. The
session start tells you when answers wait there.

When the user says they have answered ("I answered the decisions on the page, apply them"):

```bash
python3 <skill-dir>/scripts/answer_server.py list
```

For each answer:

1. Read it against the item. **The user has answered. Do not ask them the same thing a
   second time.** An answer is applied; it is not put back to them for confirmation ("do
   you mean ...?"). What kind of answer it is decides what you do:

   | The answer | What you do |
   |---|---|
   | An option, with or without a remark | The option is the `option`; the remark goes into `decided` in the user's words. A remark that narrows or adds to the option is part of the decision. |
   | An answer of the user's own, no option picked | `decided` is what they wrote; `option` is left out. Work out what follows for the documents and write it. |
   | **A condition** ("B if such errors really happen, otherwise A") | The user gave you the rule; finding the fact is your work. Look it up (the code, the logs, the documents), decide by their rule, and record in `decided` the fact you found and the option it leads to. |
   | **A question back** ("which fee is meant?", "when else does this happen?") | Answer it yourself: look it up, correct the item (the wording, the `context`), and go on. If their answer, once that is known, settles the item, settle it. |

   After applying, tell the user in one message what you understood and what you did with
   each answer ("DEC-012: support cancelled eleven shipped orders last month, so it does
   happen; B by your rule"). They correct you if it is wrong; that is cheaper for
   them than answering twice.

   An item goes back to the user only in two cases, and then it stays waiting **in the
   register**, with what you found added to its `context` and the one open point as its
   question, so that they answer on the page once more and not in a chat thread:
   - the answer contradicts a settled decision, and both cannot hold;
   - the fact the answer depends on cannot be found by any means you have (how often it
     happens in production, what the customer's contract says). Say what you looked at.

   A detail the answer leaves open and that has a reasonable default is not a reason to
   ask: take the default, say so in `decided`.
2. Apply it as any other answer (the steps above): `status`, `outcome` with `by` the person
   who answered, `on` the date of the answer, and `source` `{ "kind": "document", "label":
   "Answered on the decisions page", "ref": "docs/decisions/decisions.html" }`; then the
   requirements, `reflected_in`, and the designs that pointed to the item.
3. An answer to an item that was settled meanwhile is shown by `list` as such: tell the user,
   do not overwrite the outcome.
4. Render, then remove what was applied: `answer_server.py clear DEC-004 DEC-006`.
5. Tell the user what was recorded and which documents changed, how you read each answer
   that was a condition or a question back, and which items went back to waiting and why.

The server listens on the user's own computer only, takes a write only from a page it
served itself, and accepts nothing but an answer to a waiting item. It serves `docs/`
without `docs/local/`. Do not start it on another address or leave it running on purpose.

When someone answers only part of it, or says when they will answer, do not settle the
item; add a line to `progress`:

```json
"progress": [ { "date": "2026-12-08", "note": "They will answer after the standards meeting on 12-15." } ]
```

An item that is no longer needed (the answer was found in a document, the feature was
dropped) becomes `withdrawn` with `withdrawn_reason` and `withdrawn_on`. Do not delete items, and never reuse
an id.

### When a decision is overturned later

What was decided once and is decided differently now must not go on being cited as if it
applied. Do not edit the earlier item: it stays the record of what was decided then.

1. Add a new item for the matter as it stands now, with `"supersedes": ["DEC-011"]`, and
   settle it as any item (status, `outcome` with who said it, when and where).
2. Render the register. The earlier item is shown as replaced, with the id of the item
   that replaced it; its file is not changed.
3. Find everything that names the earlier item, when `find-dev-docs` is available:

   ```bash
   python3 <find-dev-docs skill dir>/scripts/devdocs.py impact DEC-011
   ```

4. Go through that list with the user. Each place either follows the new decision (change
   it and cite the new item or the requirement) or no longer needs the citation. A
   requirement the earlier decision led to is changed through
   `write-requirements-spec-html`, with a history line naming the new item; the designs
   that follow that requirement are then found with `devdocs.py impact REQ-...`, taken
   back to draft and confirmed again.
5. History lines that name the earlier item stay as they are.

Until step 4 is done, the renderer of every document that still names the earlier item
outside a history refuses to render, and says which file names it. The same holds for an
item that was `rejected` or `withdrawn`: it is not a basis for anything.

`supersedes` names items that were settled. An item that is still waiting is not
superseded but withdrawn, with the reason. When the item to be replaced was itself
replaced already, supersede the one that holds now. `related` is for items that merely
belong together.

### A number that should not have been an item

An item that was never a question for the project (a bundle to approve, a matter of one
person, something a requirement already settled) is not withdrawn. Withdrawn says "a fair
question that is no longer needed"; this one was wrong to ask, and while its text stands
in the register someone will read it as a question or, worse, follow its answer. Deleting
the file leaves a hole in the numbers. Make it void:

```bash
python3 <skill-dir>/scripts/render_spec.py docs/decisions --void DEC-031 \
  --about "Which editor each developer uses" \
  --wrong "It differs from person to person, and was asked as one decision for the project." \
  --right "Each person sets it on their own computer. Nothing is recorded in the project." \
  --by "<who said so>"          # --instead DEC-040 DEC-041 when it was asked again the right way
```

- Only on the user's word, and show them the three texts before you run it.
- `--about` is one line **written anew**. Do not copy the old title or question into it,
  and put no name of a person and nothing personal in any of the three. They are all that
  stays.
- The command rewrites the file to the id and these texts, under `source/void/`. The
  title, the question, the options, the recommendation, the progress and any answer are
  taken out, and the pages lose them with the render.
- The number stays taken. A void number is not counted as waiting or settled, is listed
  with the dashed mark "void", and is never a basis: a document that cites it does not
  render until the citation is taken out or replaced, the same as for a rejected decision,
  and `devdocs.py impact DEC-031` lists the documents. Go through that list with the user
  right after, because something may have been written to follow the wrong answer.
- When the command says the file was committed before, tell the user: the old text is
  still in the history of the repository, and taking it out of there is their decision.

## How the other documents use an item

The requirement, the process step, the entity, the component and so on carry only the id.
The text of the proposal or the question lives here, once.

- While the item is `waiting`, the thing it marks is shown as proposed or as having a
  question, and its document cannot be confirmed.
- When the item is settled and reflected, the mark comes off and the thing cites the
  requirement.

What the user decides in conversation with you settles the item at once: `outcome.source`
is `{ "kind": "interview", "label": "Conversation with <their name>, <the day>" }`. What a
meeting between people decided has the meeting notes as its source
(`{ "kind": "meeting", "label": ..., "ref": "docs/meetings/<date>-<words>.md" }`). A
conversation with you leaves no record of its own to point to, and needs none: the item
holds what was decided, by whom, when and why.

## Render and report

```bash
python3 <skill-dir>/scripts/render_spec.py docs/decisions
python3 <skill-dir>/scripts/render_spec.py docs/decisions --tidy       # after a status changed: move the files, then render
python3 <skill-dir>/scripts/render_spec.py docs/decisions --waiting    # a quick list
python3 <skill-dir>/scripts/render_spec.py docs/decisions --check      # validate only, write nothing
```

It writes `decisions.html` (what is waiting, by who has to answer; every item with search;
what was settled) and `decisions.md`. Every list has the item raised last first, so what
was just asked is at the top; the page has a control for the other orders (oldest first,
and under Waiting the day an answer is needed by). An error stops it. A warning names a settled item
that no requirement carries yet.

At the end of any session that added or settled items, tell the user what is waiting and
on whom, grouped by person, so that they can go and ask. That list is the point of the
register.

## project.json

```json
{ "title": "Online shop: decisions needed", "lang": "en" }
```

`lang` picks the labels; `en`, `ko` and `ja` are provided. For another language, give every
label in a `labels` object in `project.json`, using `labels/en.json` as the list of keys.
Write the items in the language of the requirements. Ids and keys stay in ASCII.

## What not to do

- Do not settle an item yourself, and do not record an outcome nobody stated.
- Do not keep a proposal or a question only inside another document. That holds for the
  rules of the team too: rules proposed and not answered are one proposal for each topic
  here (the rules with their ids in `context`, "agree to all" as the recommended option
  when you would), not a state that only the rules document shows.
- Do not open a second item for a matter that already has one.
- Do not delete an item or reuse an id.
- Do not write a summary of a meeting here; record the meeting where meetings are
  recorded and point to it.
- Do not edit `decisions.html` or `decisions.md`.
