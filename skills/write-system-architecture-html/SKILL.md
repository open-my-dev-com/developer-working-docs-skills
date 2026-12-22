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

`context.json`: the people and outside systems the system deals with, and what passes
between them. Each cites the requirement it comes from.

```json
{ "actors": [
    { "key": "member", "kind": "person", "name": "Member",
      "description": "Orders products, pays and follows the delivery.", "requirements": ["REQ-ORD-004"] },
    { "key": "payment", "kind": "system", "name": "Payment provider",
      "description": "Approves and refunds card payments.", "requirements": ["REQ-ORD-005"] } ],
  "flows": [ { "from": "member", "to": "system", "label": "Orders, payment" },
             { "from": "system", "to": "payment", "label": "Approval, refund" } ] }
```

`kind` is `person`, `team`, `organization` or `system`. `system` in a flow is the system
being designed.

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

`components.json`: the parts the system is built from (what C4 calls containers: each is
separately run or deployed), and how they talk.

```json
{ "components": [
    { "key": "db", "kind": "database", "name": "Shop database",
      "technology": { "product": "PostgreSQL", "version": "17", "support_until": "2029-11-08",
                      "checked": { "ref": "https://www.postgresql.org/support/versioning/", "on": "2026-12-01" } },
      "responsibility": "Members, products, orders and their history.",
      "requirements": ["REQ-COM-004"] } ],
  "connections": [
    { "from": "web", "to": "api", "label": "HTTPS, JSON" },
    { "from": "api", "to": "carrier", "label": "HTTPS, waybill", "async": true,
      "description": "Retried when the carrier does not answer." } ] }
```

- `kind`: `web_client`, `mobile_client`, `desktop_client`, `client` (any other program a
  person or a device runs: on a console, a terminal, a display, a machine), `gateway`,
  `web_server`, `api`, `application`, `batch`, `worker`, `library` (code that is delivered
  to be built into something else), `database`, `cache`, `queue`, `storage`, `search`,
  `other`. The kind places it in a tier of the diagram; `tier` (`client`, `edge`,
  `application`, `data`) overrides. A system need not have every tier: one program on one
  machine is one component, and the diagram shows that.
- Every component cites `requirements`, or lists under `decisions` the register item it
  waits for; otherwise the renderer refuses it. A cache or a queue needs a requirement it
  serves; "for performance" with no performance requirement is not a basis.
- `technology` needs `product`, `version` and `checked`. A managed service that has no
  version to choose (object storage, a queue service) says `"managed": true` in place of a
  version; never write a word such as "managed" or "latest" as the version. While it is
  undecided, leave it out and list the waiting register item under `decisions`.
- A part you recommend that nothing asks for: register the proposal and list its id. It is
  drawn dotted until the proposal is settled.
- A connection's `label` is the protocol and what goes over it. `async` for what does not
  wait for an answer. `from` and `to` are component keys or actor keys.
- Stop at parts that are separately run. What is inside one of them (its modules and how
  they work) is the module design (`write-module-design-html`); endpoints are the API
  design and screens the screen design.
- The database design skill reads the product and version of `database` components from
  here for its physical stage.

## 6. Infrastructure

`infrastructure.json`: for each environment, where the components run. Use the provider's
own service names, and show the networks and what may reach what.

```json
{ "environments": [
  { "key": "prod", "name": "Production", "purpose": "What members and staff use.",
    "nodes": [
      { "key": "users", "kind": "internet", "name": "Members and staff" },
      { "key": "aws", "kind": "cloud", "name": "AWS", "children": [
        { "key": "region", "kind": "region", "name": "ap-northeast-1", "detail": "Tokyo", "children": [
          { "key": "vpc", "kind": "network", "name": "VPC", "detail": "10.0.0.0/16", "children": [
            { "key": "public", "kind": "subnet", "name": "Public subnets", "detail": "10.0.0.0/24, 10.0.1.0/24", "children": [
              { "key": "alb", "kind": "load_balancer", "name": "Load balancer",
                "service": "Application Load Balancer", "requirements": ["REQ-COM-008"], "decisions": ["DEC-001"] } ] },
            { "key": "app", "kind": "subnet", "name": "Private subnets: application", "children": [
              { "key": "api_task", "kind": "service", "name": "Shop API", "service": "Amazon ECS on Fargate",
                "spec": "0.5 vCPU, 1 GB", "count": 2, "runs": ["api"], "requirements": ["REQ-COM-008"], "decisions": ["DEC-001"] } ] } ] } ] } ] } ],
    "connections": [ { "from": "users", "to": "alb", "label": "HTTPS 443" },
                     { "from": "alb", "to": "api_task", "label": "HTTP 8080" } ] } ] }
```

- A node with `children` is a frame: `cloud`, `region`, `datacenter`, `network`, `subnet`,
  `zone`, `group`. Give networks their address ranges in `detail`.
- A node without children is one thing: `service`, `server`, `database`, `storage`,
  `load_balancer`, `cdn`, `dns`, `firewall`, `gateway`, `queue`, `cache`, `monitoring`,
  `secrets`, `registry`, `pipeline`, `device` (what a person holds or a place has: a phone,
  a computer, a console, a machine), `distribution` (where the software is handed out
  from: a store, a download site, a package registry), `internet`, `user`. Give `service` (the
  provider's name for it), `spec` (size) and `count`.
- `runs` lists the components that run on the node. Every component runs somewhere, or is
  marked `"hosted": "external"`.
- A node that runs no component cites `requirements` or lists a register item under
  `decisions`.
- `connections` are what the network allows: from, to, protocol and port. They become the
  firewall or security group rules.
- Frames are laid out left to right when they hold frames, top to bottom when they hold
  only things. `"layout": "row"` or `"column"` on a frame overrides. A node of kind `row`
  or `column` with no name arranges what it holds without drawing a frame.
- Describe every environment that will exist (production, staging, development), each as it
  will really be; smaller sizes in staging are part of the design and of the cost. Ask which
  environments there will be; do not assume three.
- Give the same thing the same `key` in every environment. The document shows the
  environments side by side by key, marks the rows that differ and the things an
  environment does not have, and lets the reader switch between environments.
- On-premises works the same way: `datacenter`, `network`, `server`.

### Icons

Every node and component has an icon from its kind; name another with `icon` when it says
more (`render_spec.py --icons WORD` finds names). Never write SVG yourself, and never fetch
icons from a website. Ask the user **once** whether they will download the cloud
provider's official icon package; `references/icons.md` says how to add the icons they
give you and what to record when they decline.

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

## project.json

```json
{ "title": "Online shop: system architecture", "system_name": "Online shop", "lang": "en",
  "status": "draft", "requirements_root": "docs/requirements", "decisions_root": "docs/decisions",
  "summary": "How the online shop is built and run, and what it costs a month at three levels of use.",
  "scenarios": [ { "key": "launch", "name": "At launch", "description": "Today's phone orders, moved to the system." },
                 { "key": "year1", "name": "After a year", "description": "Orders have doubled." },
                 { "key": "peak", "name": "Sale week", "description": "Orders are about five times a normal week." } ],
  "usage": [ { "name": "Orders a day", "values": { "launch": "120", "year1": "240", "peak": "1,500" },
               "basis": "Phone orders of the last 12 months; the sale week from last year's records" } ],
  "constraints": [ { "text": "One person on the customer's side looks after the system.", "basis": "Interview, 2026-12-02" } ],
  "vendor_icons": "declined",
  "not_architectural": [ { "id": "REQ-COM-003", "reason": "Browser support is a matter for the screen design." } ],
  "history": [ { "date": "2026-12-03", "summary": "First draft.", "by": "Kim",
                 "source": { "kind": "interview", "label": "Conversation with Kim, 2026-12-02" } } ] }
```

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

## Language

Write the content in the language of the requirements. `lang` picks the labels; `en`, `ko`
and `ja` are provided. For another language, give every label in a `labels` object in
`project.json`, using `labels/en.json` as the list of keys. Keys and ids stay in ASCII.

One document, one language. Everything a person reads is in the language of
`project.json` (`lang`); ids, keys, codes, names of products and technologies, and names
in code or in the database stay as they are. Material in another language is taken over in
the document's language, not pasted.

The renderer warns about text that is probably in another language (letters of another
script, a sentence with no letter of the document's language). It cannot judge wording. A name that stays as it is written (a product, a brand, a term of the customer) is listed under `keep_as_written` in `project.json`, and the warning leaves it alone.
So after writing or changing the document, read the rendered result once only for
language, apart from checking the content: mixed languages, a term written two ways, a
sentence translated word for word. Where the tool can start a separate agent, give this
reading to one that did not write the document, with the rendered Markdown and the
language; correct what it reports in the source and render again. In Claude Code the
plugin brings this reader as the agent `dev-docs:language-reviewer`.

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
