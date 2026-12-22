---
name: discuss-requirements
description: Talks requirements through with the user and writes what comes of it straight into the project's documents, in the turn it is said. The assistant finds what is missing or undecided, asks one question at a time, gives its view with options when asked, and tells apart what the user decides, what another party decided and the user passes on, and what stays open. A decision goes into the requirement or the decision register with the conversation as its source; an open point becomes an item of the decision register. A conversation with the assistant leaves no record of its own. Use whenever the user wants to talk requirements through, be interviewed about what a system must do, fill gaps or settle open questions by conversation, or says something like "the purchasing team decided X, what should we do?". Also used when another skill interviews. Also writes up a meeting that took place between people, from the user's notes or account, as meeting notes under docs/meetings/. Not for writing the documents themselves.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Requirements discussion

This skill is a way of talking: you find what the requirements do not say yet, ask about
it, and write each answer where it belongs as soon as it is given. It has no script and
keeps no file of its own.

## A conversation with you is not a meeting

Whatever is said between the user and you is working talk, however long it goes on and
whatever it is about. It leaves no minutes, no record of the conversation and no file under
`docs/meetings/ai/`. What comes out of it goes straight into the documents:

| What was said | Where it goes | Its source |
|---|---|---|
| The user decides something that is theirs to decide | The requirement it adds or changes (`write-requirements-spec-html`), and the item of the decision register it settles (`track-decisions`) | `{ "kind": "interview", "label": "Conversation with <their name>, <the day>" }` |
| The user passes on what another party decided | The same, with that party as the one who decided and the user as the one who reported it | The same; when it was decided in a meeting, the meeting notes |
| Nobody here can answer it | A question in the decision register, with who has to answer | |
| A proposal the user wants to keep in view | A proposal in the decision register | |
| A choice about the design, with no requirement at stake | The design document, by the skill that keeps it | The same source as a decision |

The reason for a decision is written into the entry itself (the `reason` of the
requirement, the `outcome` of the item), in a sentence a reader who was not there
understands. Nothing else of the conversation is kept by this skill.

**Why there is no record of the conversation.** A record beside the documents says the same
thing twice, and a rule for when a talk is "a discussion" cannot be drawn: people talk while
they work. So there is one rule and no line to draw. Where the person working here chose to
keep a work log (`.ai/work-log/`, see `find-dev-docs`), the words themselves are kept there
for their own later sessions. That log is private and is never a source.

Records of earlier versions under `docs/meetings/ai/` stay where they are and stay valid as
the source of the entries that name them. Do not add to them.

## What stays out of the documents

People talk to an assistant the way they think aloud: they try a wording, complain, ask
something they would not ask in a meeting, paste what was at hand. Only what the project
needs goes into a document: a decision and whose it is, an answer or a fact that a
requirement rests on, a question that waits for somebody.

**Sensitive content never goes into a document**, also when it sits in the middle of what
the project needs:

- remarks about a person: ability, attitude, health, private life, how hard they are to
  work with,
- the user's own circumstances and feelings,
- secrets and personal data: passwords, keys, tokens, account numbers, the contact details
  of real people. Write what kind of thing it was, not the thing,
- internal matters not meant for everyone who can read the repository: pay, the contract
  price, margins, personnel matters, how to negotiate with the customer,
- anything the user says is not to be kept.

When a decision rests on something sensitive, write the decision and give its reason only
as far as it can be said to everyone. When you are not sure whether something is sensitive,
leave it out; a gap can be filled later, and what was pushed cannot be taken back.

## 1. Prepare

If `docs/requirements/` exists, read it first: `docs/INDEX.md` for the overview (it lists
every requirement in a line), and under `source/` the requirement files of the areas this conversation will touch, plus
`stakeholders.json` and `actors.json`. From them list what a conversation could settle:

- what waits in the decision register (`docs/decisions/`, or `render_spec.py --waiting` of
  the `track-decisions` skill): questions and proposals, especially those waiting on a party
  the user can speak for,
- requirements still `unreviewed` or `reviewing`,
- requirements with no acceptance criteria or no reason,
- non-functional qualities not yet confirmed,
- things that look missing next to what is there: a cancellation with no refund, a sign-up
  with no way to withdraw.

If there is no specification yet, start from the ground: what the system is for, what is in
and out of scope, who will use it, and what each of them must be able to do.

Ask the user what they want to cover today when it is not clear from their request. Do not
unload the whole list on them.

## 2. Talk

### Whose voice is this

A requirement is only as good as the knowledge of who said it. The user's position can change
from one statement to the next, so record it per statement, not once for the conversation:

| The user is | Example | Record as |
|---|---|---|
| Speaking as a party | "As the purchasing team, we need..." | Said by that party |
| Passing on another party's decision | "The warehouse team decided..." | Decided by that party, reported by the user |
| Giving their own view on a matter another party decides | "Personally I think..." | The user's opinion, not a decision of that party: a question for that party |

**The user decides what is theirs to decide.** Where no other party is named for a matter
(nothing in `stakeholders.json`, nothing the user said), the user is the one who decides it,
and what they tell you they want is the decision. Do not ask whose voice it is then.

Ask "Is that the warehouse team's decision, or your reading of it?" only when the matter
is one another party decides and the statement could be either. Use the names in
`stakeholders.json` when they exist, and note any party that is not on that list.

### Asking

- Ask one question at a time, the most important first, and let the answer decide what to
  ask next. When the tool has a way to put a question with answers to pick from
  (`AskUserQuestion` in Claude Code, `ask_user` in Gemini CLI, `request_user_input` in Codex
  where the mode offers it, the question dialog of Antigravity), use it for a question whose
  answer is a choice: named answers that differ in substance, each with what follows from it,
  and the context right beside the question. A question whose answer is the user's own
  account (what happens today, what went wrong) is asked openly.
- Ask for the concrete thing: who does it, under what condition, by when, how many, how fast.
  When an answer is vague ("quickly", "as needed"), ask again until there is a number or a
  rule, or the user says it is not known.
- Do not put answers in the user's mouth. Offer options only when the user is stuck, and say
  that they are options.
- When the user cannot answer, do not press and do not guess. Register it as open, and ask
  who can answer it.
- Stay with what is required. When the user starts describing how it would be built (tables,
  API paths, screen items), note it as an idea for the design and bring the conversation back
  to what must be true.

### When the user asks for your view

Answer properly; that is part of the job. Ground the answer in what exists:

- say which existing requirements the matter touches, by id, and whether it agrees with,
  changes, or conflicts with them,
- lay out the realistic options and what each one would change or leave open,
- say which one you would choose and why, and say so plainly when you do not have the basis
  to choose.

**Your view is a proposal until the user takes it.** It is decided when the user accepts
it, in whatever words: "fine", "let's do that", "that one", "I'd go with yours". A proposal
they want to keep in view without taking it yet is registered (see below); one that was
dropped in the conversation leaves nothing behind. Ask on whose behalf they accept only when
the matter is one another party decides. Their silence about a proposal is not acceptance;
their yes in any form is.

### What counts as decided

**What the person who decides tells you they want is decided, however gently it is put.**
People seldom give orders. "I'd like it this way", "this would be better", "let's go with
X", "X, I think", and what these are in the user's own language, are decisions when the
matter is theirs to decide. Do not wait for "do it", do not ask "shall I record that as
decided?", and do not ask them to say again what they have said. Write it where it belongs
in the same turn, go on, and name it in a line ("Written as decided: REQ-ORD-002, the
address can be changed until picking starts") so that a misreading is caught there.

Not decided, and registered as open:

| The user | Example |
|---|---|
| Says they have not made up their mind | "Let me think about it", "I'm not sure yet" |
| Weighs an option without taking it | "That could work too", "we might do X or Y" |
| Asks you something back | "Would X cause a problem?" |
| Speaks about a matter another party decides | See above: their view, and a question for that party |

When a statement could be read either way and a wrong reading would cost real work, ask
once, with what depends on the answer. Otherwise take it as decided and say so.

## 3. Write as you go

Do not collect answers to write them at the end: a session can stop without warning, and
what was only said is gone. In the turn in which something is decided or turns out open:

1. **A decision**: write the requirement (new, or changed with a history entry) by the rules
   of `write-requirements-spec-html`, with the conversation as its source and the reason in
   it. When it settles an item of the decision register, settle that item by the rules of
   `track-decisions` and name the requirement in `reflected_in`.
2. **An open point**: register it (`track-decisions`) before you call it open, with who has
   to answer, and say its id.
3. **Say in one line what you wrote**, with the ids, so that a misreading is caught at once.
   Do not show the whole entry and do not ask for a yes: the user corrects what is wrong.

What you proposed and the user has not taken is not written as decided. A reading of
something they left open is not written as decided either.

Render the documents you changed before you tell the user the work is finished, and read
what the render reports.

### When the conversation starts from design work

Design work is where gaps in the requirements show. Someone draws a process, lays out a
screen, designs a table or estimates a task, looks at the requirements for what it should
do, and finds that they do not say: what happens when it fails, who may see it, whether it
has to work on a phone. The design skills send that question here. There are two cases.

**A requirement turns out to be missing or unclear.** This is the usual case, and it is a
requirements conversation like any other: everything above applies.

- Keep to what is required. The design that prompted the question is the reason for
  asking, not the subject; do not settle the design here.
- The requirement is written first. The design then goes on from it and cites it.
- What nobody can answer yet waits in the decision register, with the design place named
  (`BP-ORD-002 step pick`, the order list screen, `W-5-1`), and the design shows it as
  waiting.

**The design itself has to be decided** (which colour, which layout, which of two flows),
and no requirement is at stake. The answer is written by the design skill into its own
document, with the conversation as its source. Here the design is the subject; the rule
about bringing the conversation back to what is required does not apply.

One conversation often holds both. Keep them apart: a need or a rule is a requirement and
goes to the requirements; a choice about how to build or show it goes to the design
document. When you cannot tell which it is, ask: "must this be true whatever the design
is, or is it how we would do it?"

## 4. At the end

When the user has what they came for, or the talk moves on to other work, say in a few
lines what was written (the requirements added or changed, the items settled) and what
waits, each with its id and on whom it waits. Under it, in the chat only, say in a line
what you left out and why ("Left out: the part about the supplier's contact person, and
the login you pasted"). Never write that line into a file.

## Writing up a meeting that took place

Meeting notes are for a meeting between people. When the user reports on one ("write up
today's meeting with the customer") and gives their notes or tells what was said:

- The file is `docs/meetings/<date>-<a few words>.md` (the day of the meeting), headed
  with the date, who took part with their party, and who reported it to you.
- The body has three sections, **Decisions**, **Open** and **Proposals**. Each entry is a
  heading (`#### D1. ...`, `#### O1. ...`, `#### P1. ...`) with, under it, who decided or
  has to answer, who reported it, the detail, and the requirement it affects. Write only
  what the user reports; do not fill in what the meeting "must have" agreed. Something the
  user is not sure about is an Open entry.
- Sensitive content stays out. What waits for someone is registered (`track-decisions`)
  with `Register: DEC-<n>` on the entry, and a decision that settles a registered item
  names it.
- Show the notes to the user; they are confirmed when the user says they are right in any
  words or goes on without correcting them. Then reflect them into the requirements, with
  the notes as the source (`{ "kind": "meeting", "label": ..., "ref": "docs/meetings/..." }`).

**What the user adds afterwards is not part of the meeting.** When the notes leave a gap
and you ask the user about it:

| The user's answer | Where it goes | Its source |
|---|---|---|
| "They also said X at the meeting" | Added to the notes, marked as reported by the user afterwards, and into the requirement | The meeting notes |
| The user decides it themselves, now | Into the requirement | The conversation, not the meeting |
| "I have to ask them" | A question in the decision register | |

Keeping these apart is what lets the project tell later what the other side said and what
was decided here.

## What not to do

- Do not write a record of a conversation with you, and do not open a transcript: neither
  exists any more.
- Do not write your own suggestion as a decision.
- Do not name the work log as a source, and do not copy from it into a file that is
  committed.
- Do not put anything from the list of sensitive content into a file that is committed.
- Do not commit or push.
- Do not change meeting notes the user confirmed, other than to add what they report
  afterwards, marked as such.
- Do not decide who is right when a decision that was passed on conflicts with an existing
  requirement. Show the conflict, give your view if asked, and write what the user decides
  or register that it is open.
