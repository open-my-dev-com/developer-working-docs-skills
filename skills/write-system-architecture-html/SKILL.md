---
name: write-system-architecture-html
description: Designs the system architecture from the requirements and an interview, keeping one source under docs/design/architecture/source rendered to a self-contained HTML document with diagrams, plus Markdown. Covers the context, the components and their technology with versions, the infrastructure of each environment down to the provider's service names and networks, security, operations (release, backup, logs, monitoring), the expected monthly cost of every service at several levels of use, with every part resting on a requirement. A technology the customer named is rechecked; where none is named, the designer interviews and registers a proposal with options, trade-offs and cost in the decision register for the user to approve. Use whenever the user wants a system architecture, infrastructure or server design, a technology stack chosen, a cloud or network layout, or a running-cost estimate. Use after requirements exist. Not for writing requirements, database tables, or module, API or screen design.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# System architecture

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

One source under `docs/design/architecture/source/`, one generated document. The source holds the
design and what each part rests on. What still has to be decided or answered is not kept
here: it is an item in the decision register (`docs/decisions/`, the `track-decisions`
skill), and the design points to it by id. The document shows nine tabs: overview, context,
components, infrastructure, security, operations, cost, decisions needed, traceability.

The readers are the developers and operators who build and run the system. The customer
often does not know this subject; every decision therefore starts with a summary in plain
words, so that the person who approves it knows what they approve.

## How choices are made

Nothing is in the design because systems usually have it. Every part rests on a
requirement. Where no requirement covers a choice, the path is always the same:

```
proposal in the register (DEC-012)  →  the user or the customer approves
   →  a requirement is written (usually a constraint: "the application runs on ...")
   →  the design cites that requirement
```

1. **The customer named it** in a requirement. Use it, but look at it first: is the version
   still supported and for how long, does it work with the other parts, can the people who
   will run it run it? If nothing speaks against it, cite the requirement and go on. If
   something does, register a proposal for the alternative, with what each costs them, and
   put it to the customer. Follow their answer, whichever way it goes; the customer's word
   comes first once they have heard what you found.
2. **Nobody named it.** Interview to learn the situation, then register a proposal: two or
   three options that fit this situation, what each gains and costs, what each takes to
   run, and which you recommend and why.
3. **A developer or operator named it** during the interview ("we will use Kubernetes").
   Do not write it down as decided. Register it as the leading option of a proposal beside
   the alternatives for this situation, and let the user approve. They may well choose it;
   the register then says why.

You recommend; you never decide. Approval is recorded in the register by the
`track-decisions` rules, never by you alone.

While a proposal waits, put the thing into the design and list the item's id under its
`decisions`. It is drawn dotted, marked as proposed, and the design cannot be confirmed.
When it is approved and the requirement exists, cite the requirement (keep the id under
`decisions` too, so the reader can find the comparison). When it is rejected, take the
thing out.

## Never from memory

Products, versions, support periods and prices change faster than anything else in these
documents. What you remember is out of date.

- **Version and support.** Before proposing or accepting a product, look up its current
  version and the end of its support on the maker's own pages. Record where and when in
  `checked`. Do not propose a version whose support ends within the system's expected
  life without saying so.
- **Price.** Take every unit price from the provider's own price page, for the region in
  use. Record where and when. A price you could not look up stays empty with a question
  in the register; never write an estimate in its place.
- **No web access.** Say so, and register a question for someone who can look it up.
- **Trust.** For a product or service that will hold the customer's data, note who
  provides it, in which country the data is kept, and any known security incident that
  bears on this use, found by searching now, not from memory. Record it in the `checked`
  of the decision that proposes the product ("searched <where> on <date>: none found"), not
  as narrative in a component. If something gives reason to doubt it is safe for this customer's
  data, say so with the source before proposing it, and let the user weigh it. Do not rule
  anything out by its origin alone, and do not stay silent either.

## Workflow

1. Read the requirements and what exists
2. Interview for the situation
3. Context
4. Decisions, one at a time
5. Components
6. Infrastructure
7. Security and operations
8. Cost
9. Render, review, confirm

Steps 3 to 8 are not strictly in order; a decision changes components, which change the
infrastructure and the cost. Render often.

## 1. Read

- `docs/requirements/source/`: every `nonfunctional` requirement and every `constraint`
  is input here. So is any functional requirement that implies a part (email is sent, files
  are uploaded, another system is called).
- `docs/processes/source/` if present: the steps done "in the new system" and the outside
  parties show who uses the system and what it talks to.
- `docs/meetings/` for what was already said about servers, tools, contracts and money.
- `docs/design/architecture/source/` if it exists: you are updating, not starting over.

Work from agreed requirements. When a need comes up that no requirement states (recover
within an hour, keep data in the country), have it added with `write-requirements-spec-html`
first; the design then cites its id. This skill never edits `docs/requirements/`.

## 2. Interview

The requirements rarely say enough to design from. Ask, the way the `discuss-requirements`
skill describes when it is available, and have each answer written where it belongs (a
requirement, an item of the decision register) with the conversation as its source.

- **Use.** Who uses it, how many, how often, when is it busiest, how fast does that grow?
  This, not a budget figure, is what the design and the cost are worked out from. People
  seldom state a budget, and the right amount depends on use anyway. Record it in
  `project.json` as `usage`, with who said each number or how you worked it out, for at
  least the expected level and one or two others (`scenarios`: growth, a peak).
- **Stopping.** How long may it be down, and how much data may be lost? At what hours does
  that matter?
- **Data.** What is personal or confidential? Must it stay in a country? How long is it kept?
- **People.** Who will operate it, how many, with what experience, at what hours? A design
  one part-time operator cannot run is wrong however good it looks.
- **What exists.** Servers, cloud accounts, contracts, in-house standards, other systems to
  connect to, tools the team already uses.
- **Limits.** Deadlines, rules the customer must follow, things that are not allowed.

### When the answer is not known yet

The person you talk to often has to check with someone else. **Never guess and never drop
the question.** Register it as a question with the `track-decisions` skill, with who has
to answer, and list its id under `decisions` at the place it belongs to:

```json
{ "topic": "incident_response", "decisions": ["DEC-011"] }
```

Anything can wait on a question: a component whose technology is open, a node, a security
or operations topic, a cost item without a price, an actor. The document shows the question
at that place and lists every waiting item by who has to answer; the design cannot be
confirmed while one waits. At the end of a session tell the user what is waiting and on
whom. When the answer comes, settle the item in the register, have the requirement
written, and write what it decides here.

## 3. Context

Read `references/context.md` before you write `context.json`: the people and outside systems the system deals
with, and what passes between them, each citing the requirement it comes from.

## 4. Decisions

Choices are not recorded in this skill. Each is a proposal in the decision register; the
`track-decisions` skill says how to write one. For an architecture proposal, `raised.doc` is
`architecture`, and take particular care that:

- `context` holds the facts of the situation, from the interview, that the choice turns on
  (one operator, five times the load in one week);
- every option gives `cost` and `operations` (the work to run it), so that options can be
  compared on what matters to this customer;
- `reason` says why this one for this situation, not why the product is good in general;
- `checked` covers every version, support date and price you relied on.

Make a proposal for every choice that is hard to change later or that someone will ask
about: where it runs, the language and framework, each data store, how users sign in, how
it is released, how it is backed up and watched, each outside service. Do not make one for
what follows directly from another choice.

Put one proposal to the user at a time, or a few related ones together, in plain words. Do
not hand over ten to approve at once.

The Decisions needed tab shows the register items this design points to or that were
raised from it, with their options and outcome, so the reader need not leave the document.

## 5. Components

Read `references/components.md` before you write `components.json`: the parts the system is built from (each
separately run or deployed) and how they talk. A part is there because a requirement or an approved decision
needs it.

## 6. Infrastructure

Read `references/infrastructure.md` before you write `infrastructure.json`: for each environment, where the
components run, with the provider's own service names, the networks and what may reach what. Icons are named, never
drawn: `references/icons.md` says how icons of a provider are added.

## 7. Security and operations

Read `references/concerns.md` before you write `concerns.json`: the lists of topics are fixed so that nothing is
forgotten, each topic is asked and then recorded with its answer or with the reason it does not apply, and an
environment that is handled differently is recorded as an exception.

## 8. Cost

`costs.json`: one item for each thing that is paid for, in each environment, with the unit
price looked up now, where it was read and when, and the quantity per scenario with its
basis. Labor is not included. **Read `references/cost.md` before writing it**: it has the
file, the rules for prices and quantities, and what to do with a price that cannot be
found. Never write a price from memory.

## 9. Render, review, confirm

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/architecture
```

It writes `architecture.html` and `architecture.md`. An error stops it; fix every one.
Warnings name what to look at: topics not settled, requirements nothing answers, nodes
without cost, proposals and questions waiting and on whom.

Agreed non-functional requirements and constraints that nothing in the design cites are
listed. For each, either answer it in the design, or list it in `project.json` under
`not_architectural` with the reason.

Render the register as well (`track-decisions`), so that the list of what is waiting is up
to date.

Walk the user through it: the context, the proposals one by one, the cost and what drives
it, what is waiting. The design is `draft` until no register item it points to is waiting,
every topic is settled, and the user confirms it; then set `status`
to `confirmed` with `confirmed_by` and `confirmed_on`. When a confirmed design changes,
set it back to `draft` and add a line to `history`.

Report where the files are, what was decided and by whom, what is proposed and what is
waiting on whom, and the expected monthly total for each scenario, in the customer's
currency when it differs, with whether it is complete.

## project.json and the language

Read `references/project.md` before you write or change `project.json`, and `references/language.md` before you
write any text of the design.

## The example

`assets/example/` is a small shop on AWS, rendered. Its structure is what to follow. Its
versions, dates and prices are illustrative and are not to be copied: look everything up.

## When the requirements do not say enough

Choosing technology and laying out servers shows what the requirements leave out: how many users, how fast, how long it may be down, where data may be kept. That is normal: some gaps only show when the work is done in earnest. Going back
is part of the work, not a failure of it, and it follows one path so that nothing is
decided in the wrong place:

1. **Stop on that point.** Do not settle it here as a matter of architecture; what must be
   true whichever way it is done here is a requirement. Go on with the parts that do not
   depend on it.
2. **Have it settled as a requirement.** A requirements conversation with
   `discuss-requirements`, saying which place raised it (the component or the concern, such as `api` or security: backup), then reflected with
   `write-requirements-spec-html`. This skill never edits `docs/requirements/`.
3. **If nobody can answer yet**, register the question (`track-decisions`) and list its id
   under `decisions` at the place that waits for it. The part shows as waiting and the design cannot be confirmed meanwhile.
4. **Come back and cite it.** The component, concern or cost item names the requirement id.
5. **Look at what else it touches.** A requirement that was added or changed for this work
   may be named elsewhere: `devdocs.py impact <REQ id>` of `find-dev-docs` lists the
   places. Tell the user; each is carried through by the skill that owns it.

## When a requirement changed

A architecture rests on the requirements it names. When one of them changes or is retired after
the design was confirmed, the places that name it may no longer be right. The `find-dev-docs` skill
lists them (`devdocs.py impact <REQ id>`, `devdocs.py stale`); they also show in the index at
session start. Carry the change through here, place by place.

Follow `references/situations.md`, "When a requirement changed": read what changed, go
through the places with the user, change what is agreed, and confirm again only on the
user's word. Never move a confirmation date on your own to clear the list.

**Whenever this document is confirmed, the first time too**, record which state of its
requirements it was confirmed against, if the `find-dev-docs` skill is available:

```bash
python3 <find-dev-docs skill dir>/scripts/devdocs.py seen architecture
```

It writes `requirements_seen` into the source (each requirement named, with the number of
changes it has had). With that record, a later change is told from an earlier one exactly,
also when both happen on the same day. Without it only the dates can be compared, and a
change on the day of the confirmation is listed as one to look at.


## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats; this document is the kind `architecture`).
When a format applies or the customer has one, follow `references/situations.md`, "When
the customer has its own format". With no company format, the document rendered here is
the deliverable.

## Written to be read

People build from this document, so it has to be read, not only complete. Detailed does not
mean long paragraphs: a cell that lists ten things in one run of text is not read, and a
change to one of them cannot be seen.

- One statement per entry: a sentence or two. The renderer refuses a paragraph over 300
  characters in the source.
- Particulars go one by one, as separate entries or list items, not strung together with
  commas and brackets.
- Say a thing once, in the place it belongs, and refer to it from elsewhere.
- An id of another document is never left alone. The renderer writes the name with the id
  in brackets, "Cancel an order (REQ-ORD-002)", for a requirement or a register item it
  can read, in running text as well. Write only the id in the source; do not type the name
  beside it, it would go stale.

## What not to do

- Do not add a part, a service or a tool because systems usually have one.
- Do not write down what a developer or the customer said as decided without setting it
  beside the alternatives and getting approval.
- Do not keep a proposal or a question inside this design; it is an item of the decision
  register, and the design lists its id.
- Do not write a version, a support date or a price from memory, and do not estimate a
  price you could not find.
- Do not answer a question yourself, and do not approve anything yourself.
- Do not rule a product out, or wave it through, because of where it comes from. Report
  what you found about its safety for this customer's data and let the user decide.
- Do not design modules, classes, APIs, tables or screens here.
- Do not edit `docs/requirements/` or any generated file.
- Do not redraw or recolor a provider's icon, and do not fetch icons from the web.
