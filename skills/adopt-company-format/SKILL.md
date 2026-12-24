---
name: adopt-company-format
description: Establishes how a document is written in a customer's or company's own format, once per format, and records it as a writing process the other skills then follow. Use when the customer has its own template for a requirements specification, a design document, a test specification or another working document (an Excel or Word template, a house style, a finished sample), when documents must be delivered in the company's format, or when a document of a kind that has a company format is about to be written and no writing process exists yet. The skill receives the template, reads how it is built, finds out what the AI can do with that kind of file here and what must be prepared, matches what the template asks for against what the project records, has the user decide every gap, writes the process under docs/formats/, and proves it by writing one document with it. It holds no format and generates no files by program.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Adopting a company format

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

Companies that have a document format expect their documents in it. The formats differ from
company to company: one keeps its screen designs in an Excel workbook with a sheet per
screen, another in a Word file with numbered chapters, a third has only a finished document
everyone copies. No skill can carry these formats in advance.

What can be fixed in advance is **how a format is adopted**. This skill does that once per
format and leaves a **writing process**: a document in the project that says, for this
customer and this kind of document, exactly what is written into which place of the
template (which sheet and cell, which chapter and table), from which part of the project's
source, in which form and in which order, and how the result is checked. From then on a document of that
kind is made by following the process, not by working the format out again.

```text
docs/formats/
  <format id>/
    process.md        the writing process (this skill writes it, people read it)
    template/         what was received, untouched
```

**What stays as it is.** The project's own source (requirements, designs, tests under
`docs/`) is still written first, with the skill for that document. It is what the
requirement tracing and the document search work on. The customer's document is written
from it by the process. If the customer wants only their own document, that is their
decision to state; do not drop the source on your own.

**What this skill is not.** It is not a converter and holds no template. Do not build a
program that fills a particular template into this skill or into the project unless the
process the user agreed to says a program is how this format is written.

## When there is no company format

Ask once, when a document is first to be delivered: does the customer or the company have
a format for this kind of document?

- **Yes** and a template or sample can be had: continue below.
- **Yes** but nothing can be had yet: record it in the decision register (`track-decisions`)
  with whom it is waited on. Write the source in the meantime; nothing in it is lost.
- **No**: the documents of the other skills are the format. Nothing to do here.

## 1. Receive

Ask for, and say what each is for:

| What | Why |
|---|---|
| The empty template | The form the document must have |
| A finished document in that format, if one may be shown | How the form is really used: how much is written in a box, in which tone, what is left empty |
| The customer's writing rules or review checklist, if any | What a reviewer on their side will reject |
| Who on the customer's side accepts the document | Whom to ask when the template leaves something open |

Then ask where the files may be kept:

- In the repository, under `docs/formats/<id>/template/`: the normal case when the
  repository belongs to the company whose format it is.
- Not in the repository: under `docs/local/formats/<id>/template/`, which is never
  committed. A finished document from another project almost always belongs here.

Never edit what was received. Work on copies.

Start the process file:

```bash
python3 <skill-dir>/scripts/formats.py new <id> --kind screen --customer "<name>" --lang ko
```

`<id>` is short and lowercase (`acme-screen`). `--kind` is the kind of document the format
is for: `requirements`, `process`, `architecture`, `database`, `codes`, `rules`, `coding-rules`, `ui`, `screen`, `environment`, `operation`, `api`, `plan`,
`unit-test`, `integration-test`, `system-test`, `acceptance-test` or `other`; give several with commas when one template
serves several. The command creates the folder and a `process.md` with the sections `references/process-file.md` lists,
in the language given with `--lang` (`en`, `ko` or `ja`; pass the project's language, since
without it the sections are in English).

## Steps 2 to 5

| Step | What is done | Done when | Read first |
|---|---|---|---|
| 2. Read the template, place by place | Every place of the template that takes content is named | You can say for each place what it is, exactly where | `references/template.md` |
| 3. Make sure the file can be written here | The tool that writes this file type in this environment is found and tried | A file of that type was written and opened, or the user was told it cannot be | `references/template.md` |
| 4. Match the template against what the project records | Each place is given its origin in the project's sources | Every place has an origin, is filled later by someone else, or is a question | `references/matching.md` |
| 5. Write the process | `docs/formats/<id>/process.md`, for an AI in a later session | Someone who was not in this conversation could write the document from it | `references/process-file.md` |

**Read the file of a step when you reach it**, also when the conversation was summarized and the file is no
longer in front of you. Do not describe or use a template you could not read.


## 6. Prove it with one document

A process that has not been used is a guess. Choose one real document of the project (one
screen, one function), preferably not the simplest, and write the customer's file by
following the process literally, place by place. Where you have to decide something the process does not
say, stop: that is a hole in the process, and it is fixed there, not in the document.

Set the state to `trial`, and have the user look at the result in the real application.
Better still, have the person on the customer's side who accepts such documents look at it.
Take what they say into the process, repeat if it changed much, and when the user says it
stands, set the state to `agreed` with their name and the date.

## Afterwards: writing documents in the format

The other skills look for a writing process before they deliver (the index `docs/INDEX.md`
of `find-dev-docs` lists the formats and what each applies to). When one applies:

1. The source is written and confirmed as always.
2. The customer's document is made by following `process.md`, section "Writing order",
   step by step.
3. The checks of the process are done, and the user is told what was made, where it is,
   and which places were left empty on purpose.

When a case comes up that the process does not cover, do not improvise it in the document.
Come back to this skill, settle it with the user, add it to the process and its history,
and then continue. When the customer changes the template, the process is revised the same
way and goes back to `trial` until one document has been made with it again.

## What not to do

- Do not describe or use a template you could not read.
- Do not promise to write a file type before the round-trip check has been looked at by a
  person in the real application.
- Do not write a place as "the purpose box" when it can be written as a sheet and a cell.
  A process without exact places has to be worked out again by whoever follows it.
- Do not settle for a process in which a person copies the content into the template.
- Do not build a filling program for a template into the skill. If a program is how this
  format is best written, that is a way agreed in the process, made for that project.
- Do not fill a box of the template with something nobody said because the box is there.
  An empty box with a decision behind it is correct.
- Do not change the customer's template: no added columns, renamed sheets or restyled
  cells, unless the customer said so and the process records it.
- Do not keep a customer's finished document from another project in the repository.
- Do not stop writing the project's own source because a company format exists.
