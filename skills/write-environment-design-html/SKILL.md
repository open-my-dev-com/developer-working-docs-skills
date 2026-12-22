---
name: write-environment-design-html
description: Designs how the environments of a system are built, under docs/design/environment/, from the system architecture, the requirements and a conversation with the user. For each environment of the architecture (development, staging, production) it settles what every resource is set to and what each setting rests on, who gets in and how, the order in which an environment is built with a check for each step, and how software is released and taken back, with a record of releases. The design is the source the infrastructure code follows, and a setting names the place in the Terraform or other code that implements it, and the document shows what the code does not cover yet. Secrets are never written, only where they are kept. Renders one HTML document with a Markdown copy. Use for an environment design, an infrastructure detailed design, a parameter sheet, a build or installation procedure, a release procedure, or when the architecture is settled and the environments are about to be built.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Environment design

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

The architecture says what the system consists of and where it runs. This document says how
that is actually set up: the value of every setting in every environment, who may get in,
in which order the pieces are built, and how software reaches an environment. It is what a
person builds from, and what the infrastructure code is written from.

```text
docs/design/environment/
  source/                       the only place that is edited
    project.json                title, state, where the infrastructure code is, history
    scope.json                  every area of building an environment: designed here, not applicable, or elsewhere
    environments.json           the environments and what distinguishes them
    types/<type>.json           the checklist of a resource type: every argument it has, read from its documentation
    resources/<area>/<key>.json one resource that is created: every argument answered, per environment
    access.json                 roles, and who gets into which environment how
    build.json                  the build steps in order, each with its check
    deploy.json                 how software is released and taken back; the releases made
  environment.html, environment.md   generated
```

**The design comes first, the code follows.** Where the infrastructure is code (Terraform,
CloudFormation, Ansible, scripts), this document is still written, and it is the source:
a setting is decided here with its reason, and the code is changed to match. A resource
names the place in the code that creates it (`code`), so the document shows which
resources the code does not cover yet. Do not derive the design from the code and call it a
design; when a project already has code and no design, that is an existing project to take
in (`init-dev-docs`, `extract-requirements`), and what the code does becomes a setting only
once someone has said that it is intended.

## Detailed enough to build from

The test of this design is simple: **someone who was not in the conversation can build the
environment from it without deciding anything themselves.** Every decision they would have
to make is one the design failed to make, and in an environment those are the decisions
security depends on: which port is open to whom, which role may do what, what is encrypted
with which key, what is logged, what can be deleted.

A long interview is not a fault of the method. It shows how much had not been decided yet,
and most of what comes up is a requirement nobody had written down (see "When the
requirements do not say enough"). Six things make the design complete and checkable:

1. **Every resource that is created is designed, one by one.** Not the boxes of the
   architecture diagram, but what is actually created: each subnet, each route table and
   its association, each security group, each role and each of its policies, each log
   group, each alarm. A box of the diagram usually becomes several resources. Each resource
   has a type, and says which node of the architecture it realises or why it is outside
   the diagram.
2. **Every resource type has a checklist read from its documentation.** `types/<type>.json`
   lists every argument the type has, with where and when that list was read. A resource
   answers the arguments of its type, and the renderer refuses the design while a required
   or security-relevant argument is unanswered. What is on the checklist is never from
   memory.
3. **Everything a resource points to is in the design.** A security group named in a rule,
   a role a task runs as, a subnet a database sits in: each is a reference to another
   resource of the design, and the renderer refuses one that does not exist. A reference
   also says **which attribute** of the other resource is used (`id`, `arn`, `name`), so
   nobody has to choose.
4. **Every value can be used as it stands.** No placeholder (`<db endpoint>`), no sentence
   in the place of a value ("as in the architecture"). Where a value contains something
   another resource provides, it is written `${resource.attribute}`; `${env}` is the key of
   the environment; anything else that is filled in is a token declared once in
   `project.json` with what it stands for and where the value comes from. The renderer
   refuses a placeholder and a token that resolves to nothing.
5. **How the code is set up is designed too**: the tool and its version, the providers and
   their versions and settings, where the state is kept, how an environment is chosen when
   the code is run, how the code reaches each account, the units the code is run in, and
   how a value gets from one unit to another. Without these, nobody can write the first
   file.
6. **The build order creates every resource, in an order that works.** Each resource
   belongs to one build step; a step never needs something a later step creates; resources
   that point at each other in a circle are refused, because no order can create them.

On top of this, every area of building an environment is answered (`scope.json`: accounts
and organisation, accounts of people, authentication between systems, network, domains and
certificates, servers and middleware, data stores, external services, build and release
tooling, monitoring and logs, developers' working environment, licences and contracts:
designed here, not applicable with the reason, or covered elsewhere with where), and the
naming rule is settled before the first resource is named. `references/questions.md` lists
what to ask in each area.

### How an argument is answered

Each argument of a resource gets exactly one of these:

| Answer | Meaning | Needs |
|---|---|---|
| `value` / `values` | The value, the same everywhere or per environment | A basis |
| `ref` / `refs` | Another resource of this design, with `attr`: which of its attributes is used | A basis |
| `rows` | A list of rules or blocks, one row each | A basis per row |
| `secret` | A secret: no value, only where it is kept | A basis |
| `na` | Does not apply, with the reason | |
| `default: true` | The platform's default is kept, deliberately | A basis when the argument is security-relevant |
| `decisions` | Not decided: waits on an entry of the decision register | The entry |

**Required and security-relevant arguments must each be answered**: none of them is left to
a default silently, and keeping a default on a security-relevant argument is itself a
decision with a reason ("the default is no public access, which is what the standard
demands"). The **other** arguments are gone through with the user as well; those that stay
at the platform's default are covered by one recorded agreement per resource
(`defaults_agreed`: who agreed and when), and the document lists them with their defaults.

Which arguments are security-relevant is decided when the checklist is made, by a person:
everything about who can reach the resource, who can use or change it, what is encrypted
and with what, what is exposed, what is logged, and what protects it from deletion or
loss. `checklist.py` proposes a first marking; `reviewed` in the type records who went
through it.

## Written to be read

Detailed does not mean long paragraphs. A cell that lists ten things in one run of text is
not read, and a change to one of them cannot be seen.

- **One statement per entry.** `how`, a `basis`, a `note`, a line of `do` each say one
  thing in a sentence or two. The renderer refuses a paragraph over 300 characters.
- **Particulars go one by one.** The entries of the code set-up and the naming rule take
  `items` (`[{"name": "Bucket", "value": "..."}]`) under a one-sentence `how` or `rule`;
  `do` of an operation is a list when it has several commands, one per line.
- **A command stands on its own line**, written out in full, not inside a sentence.
- **Say a thing once.** A rule that holds for every resource belongs in the code set-up or
  the naming rule, not in the basis of each resource. A setting that is the same on every
  resource (the tags an organisation requires) is answered once under `common` in
  `project.json`: `"common": { "tags": { "value": { "System": "shop", "Environment": "${env}" }, "basis": "Naming standard, section 3." } }`.
  It then holds on every resource whose type has that argument, and a resource writes only
  what it adds, without a basis: `"tags": { "value": { "Name": "shop-${env}-api-sg" } }`.
- An id of another document is never left alone. The renderer writes the name with the id
  in brackets, "Cancel an order (REQ-ORD-002)", for a requirement or a register item it
  can read, in running text as well. Write only the id in the source; do not type the name
  beside it, it would go stale.

## Nothing is set because it is usually set that way

A parameter sheet invites filling in. Every setting here must rest on something:

- a **requirement** (availability, retention, where data may be kept),
- a **decision** of the decision register,
- or a stated **basis**: who said it and when, the customer's standard and its section, the
  vendor's documentation with the date it was read.

The renderer refuses a setting with none of these. A value nobody present can give is not
guessed: it is left without a value and waits on an entry of the decision register
(`track-decisions`), and the document shows it as not decided.

Never write a size, a version, a limit or a price from memory. Products and versions are in
the architecture and are not repeated here. What a service offers (instance classes,
limits, defaults) is read from the vendor's current documentation and the date is given in
the basis.

**Secrets are never written**: no password, key, token or certificate, in no environment,
not even as an example. A secret setting has no value and says where it is kept
(`"secret": {"kept_in": "..."}`). The renderer refuses a value on a setting that looks
like one.

## Workflow

1. **Read** the architecture (`docs/design/architecture/source/`: `infrastructure.json` has
   the environments and their nodes, `components.json` the products and versions,
   `concerns.json` the security and operation decisions), the non-functional requirements,
   the decision register, and `docs/design/environment/source/` if it exists (then you are
   updating). Use `find-dev-docs` to find what was said about environments, sizes, access
   and releases.
2. **Scope, naming and how it is built.** Go through the twelve areas with the user and record each in
   `scope.json`. Ask for the customer's standards (security, naming, account management,
   logging); where one exists it is the basis for the answers of its area. Settle the
   naming rule (`naming` in `project.json`). When the infrastructure is code, settle the
   set-up of the code with the user before the first resource (`code` in `project.json`):
   tool and version, providers, state, how an environment is chosen, how each account is
   reached, the code roots, and how a value passes from one root to another.
3. **Environments.** They are those of the architecture, by the same keys. For each, settle
   with the user who uses it, what data it holds (real, masked, made up), how it differs
   from production and why, and when it is available.
4. **Resources, area by area.** For each area that is designed here:
   - list with the user every resource that has to be created for it (take
     `references/questions.md` as the reminder of what an area contains), starting from the
     nodes of the architecture and going down to what each needs around it;
   - for each type among them, make the checklist from its documentation and review the
     security marking;
   - go through each resource argument by argument. Ask about every required and
     security-relevant argument; offer what the requirements and the customer's standards
     already imply ("availability 99.5% means a standby in a second zone in production: is
     that the intent?"); then read the remaining arguments with their defaults to the user,
     answer those that matter, and record the agreement for the rest.
   Render after each area and tell the user which are done.
5. **Access.** Who gets into which environment, what they can do, how they get in, and what
   needs approval. This is decided by the user and usually by the customer's rules; ask for
   those rules instead of proposing habits.
6. **Build order.** The steps to build one environment from nothing, in order, each with
   who does it and **how it is known to have worked**. A step without a check is not done.
   Whatever is not run by code is written out operation by operation (see `build.json`
   below): where nothing is code, that is the whole build procedure.
7. **Release.** For each thing that is released: how, when, who approves, the steps, the
   check afterwards, and how it is taken back. A release that cannot be taken back says so
   and says what is done instead.
8. **Build review.** Before the design is confirmed, have it read by someone who was not in
   the conversation: a fresh session or agent given only `docs/`, or a person. They write
   the infrastructure code (or, for a build by hand, walk through the steps on paper) and
   list **everything they had to decide or assume themselves**, however small. Each entry
   is a hole: answer it in the design or register it as a decision, and repeat until the
   list is empty. Record the review in the history. A design that has not passed this
   review is not confirmed.
9. **Render**, show the user, and correct. The state stays `draft` until the user confirms;
   it cannot be confirmed while a decision it waits for is open.

This is a long interview. Do it in sittings, one area at a time, render after each, and
tell the user which areas are done and which are left. Keep what is not yet known visibly
open. Recommend where you
have grounds, say what the grounds are, and let the user decide.

### When the requirements do not say enough

Designing the environments is where missing non-functional requirements show: nobody said
how long logs are kept, how fast the system must be back after a failure, or who may see
production data. That is normal. Do not fill the gap with a usual value.

1. Say what is missing and which setting it blocks.
2. If the user can answer now, the answer is a requirement: record it with
   `write-requirements-spec-html` (or `discuss-requirements` when it needs a conversation
   with others first), then come back and cite its id.
3. If nobody present can answer, register it with `track-decisions` (raised from `environment`,
   with the setting as the place) and leave the setting without a value.
4. Go on with what does not depend on it.
5. When the answer arrives, update the requirement, then the setting.

A gap in the architecture is handled the same way: an environment or a resource the
architecture does not have is added there first. The renderer refuses an environment that
is not in the architecture, and a resource that is neither a node of it nor marked
`outside`.

## The source

The source is under `docs/design/environment/source/`:

| File | Holds |
|---|---|
| `project.json` | title, language, naming rule, settings common to every resource, the set-up of the code, status and history |
| `scope.json` | each area: designed here, done elsewhere, not needed (with the reason), or still to be designed here |
| `environments.json` | the environments in the order they are built |
| `types/<type>.json` | the checklist of one resource type: every argument its documentation lists |
| `resources/<area>/<key>.json` | one resource: an answer to every argument of its checklist |
| `access.json` | roles, and what each may do in which environment |
| `build.json` | the steps in the order they are done, and the builds that were done |
| `deploy.json` | how each thing is released, checked and rolled back, and the releases made |

**Read `references/source.md` before writing or changing any of them.** It has every file
with an example, each field, how a value refers to another resource, and what the renderer
refuses. Do not write a source file from this table alone.

## Render

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/environment            # environment.html, environment.md
python3 <skill-dir>/scripts/render_spec.py docs/design/environment --check    # validate only
```

Python 3, standard library only. The document has: the environments, the naming rule, the
scope by area, how the code is set up, the tokens used inside values, the list of every
resource and the settings that differ between environments; every resource with every
answered argument and its basis, what must exist before it, which of its attributes others
use, and the arguments kept at default; access; the build order; release with the record of releases; and what is
open: decisions waited for, resources not in the code yet, the checklists with where each
was read, and where each requirement is met.

Tell the user what was settled, what waits and on whom, and which settings the code does
not implement yet.

## From the design to the code

When a setting is added or changed here and the infrastructure is code:

1. Change the design first, with its basis and a history entry, and render.
2. Change the code to match, and put the place into `code`.
3. The document's list of settings not in the code is the work still to do.

When someone changed the code first, do not copy the new value into the design. Ask why it
changed; the answer is the basis, or the change is undone.

## When a requirement changed

`devdocs.py impact REQ-...` (the `find-dev-docs` skill) lists the settings, rules and
steps that cite a requirement. For each, decide with the user whether the value still
holds, change it with a history entry, render, and have the design confirmed again
(`devdocs.py seen environment` records which revision of each requirement it was
confirmed against). Then the code follows as above.

## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats).
When a format applies or the customer has one, follow `references/situations.md`, "When
the customer has its own format". With no company format, the document rendered here is
the deliverable.

## Language

The document is written in the language of the project (`lang`); labels exist for `en`,
`ko` and `ja`, and another language gives them in `labels` of `project.json`. Keys, ids
and values that are names of the platform (an instance class, a region) stay as they are.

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

## What not to do

- Do not write a secret, in any form, in any file of this design.
- Do not give a setting a value because it is the usual one. No basis, no value.
- Do not skip an area or a question because the answer seems obvious, and do not answer
  it yourself. Ask, or record why it does not apply.
- Do not summarise rules ("the application can reach the database"). Write each rule and
  each permission as its own row, and every policy document in full.
- Do not write a checklist from memory, and do not leave out an argument because it is
  rarely used. The checklist is the documentation's list.
- Do not answer a security-relevant argument with "default" without saying why the default
  is right, and do not put anyone's name under `defaults_agreed` who has not gone through
  the list.
- Do not design at the level of the diagram's boxes. What is not a resource of its own in
  the design gets decided by whoever builds it.
- Do not leave a placeholder or a sentence where a value belongs, and do not point at
  another resource without saying which attribute is used.
- Do not leave the set-up of the code (versions, state, accounts, how an environment is
  chosen, how values pass between code roots) to whoever writes it.
- Do not record a build or a release that has not happened.
- Do not rely in a note or a basis on an argument that is not answered ("monitoring is
  off"): answer that argument.
- Do not write versions, sizes, limits or prices from memory.
- Do not choose a product or a version here; they are in the architecture. An argument
  that takes one (`engine`, `engine_version`) is answered with the architecture's value and
  names the architecture as its basis.
- Do not add an environment or a resource here that the architecture does not have; add it
  there first, or mark what is truly outside it.
- Do not describe the code and call it the design, and do not let the code change without
  the design.
- Do not write a build step without a check, or a release without the way back.
- Do not rewrite the record of releases.
- Do not confirm the design yourself, and do not edit `environment.html` or
  `environment.md`.
