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
serves several. The command creates the folder and a `process.md` with the sections below,
in the language given with `--lang` (`en`, `ko` or `ja`; pass the project's language, since
without it the sections are in English).

## 2. Read the template, place by place

The process has to name exact places, so read the template down to them. For Excel and
Word files this lists what is where:

```bash
python3 <skill-dir>/scripts/formats.py read <template.xlsx | template.docx> [--out FILE]
```

For a workbook it gives, per sheet, every text with its cell or merged range, the empty
formatted boxes, the rows of empty formatted cells that form a table waiting to be filled,
formulas, cells with a choice list, and where pictures and shapes sit. For a Word file it
gives the paragraphs with their styles and every table with its rows. It only reads. For
any other type, read it with a tool of this environment that can open it, or ask the user
for the file saved as .xlsx or .docx, a PDF, or pictures of each page. Do not describe a
template you have not seen.

Then look at the template as a person would (and at the finished sample, if there is one)
and take down, **for every place that is filled in**:

| File type | A place is named by |
|---|---|
| Excel | Sheet and cell or range (`Cover` D11:F11). For a table: the header row, the first data row, the prepared rows, and each column |
| Word | Chapter (its heading number and text), then the paragraph under it, or the table with its row and column |
| Other | Whatever names one spot without doubt in that format: page and field name, slide and placeholder |

and for each place: what the box is called, what it asks for, and how it is written in the
finished sample (sentence endings, terms, how much detail, what is left empty). Note also
what the template fixes about form: the unit of a file, file names, numbering, the cover,
the revision history, page set-up.

Where the template does not show what a box is for, ask. A guess here is repeated in every
document written afterwards.

## 3. Make sure the file can be written here

The point of the process is that the AI writes the customer's document. Find out with
which tool that works in this environment; do not assume from the file type.

1. **What can write this file here?** Name the tools actually present (a document skill or
   connector, the application itself, a library).
2. **Does a written copy keep the template?** Make a copy, write one harmless value with
   the tool, and have the user open the copy in the real application. Merged cells, shapes,
   pictures, headers and footers, print areas, macros and protection are what breaks. Some
   libraries keep cell values and silently drop shapes and pictures when they save a file
   they opened; that cannot be seen without opening the result. Try the next tool when one
   fails.
3. **If nothing here writes it safely, what would?** An add-in, a connector, a permission,
   a different file version, the template unprotected. Say exactly what is needed and who
   has to arrange it, and wait for it: the process is finished once the file can be
   written.

If it cannot be made possible at all, say so plainly. Then the customer either accepts the
project's own format (record who agreed, in the decision register too) or the format is
not adopted; a process in which people copy the content over by hand is not what this
skill is for.

What stays with people is only what is theirs by nature: a signature, an approval, a number
their system gives out.

## 4. Match the template against what the project records

Go through the places of step 2 one by one and say where each comes from in the project's
source: which document, which field. Use the source and the generated document of the
skill for that kind of document as the list of what exists.

Three lists come out, and the user decides the second and third item by item:

1. **Matches**: the template asks for it and the project records it. Note every change of
   form: a list written as lines in one cell, a code shown as its label, our "in / out /
   both" written "I / O / I/O", a version n written "1.(n-1)", which picture (numbered or
   plain) at which size.
2. **The template asks, the project does not record it.** For each place: recorded from now
   on (then it is a gap in the source: add it there with its skill, or ask through
   `discuss-requirements` when nobody knows the answer), filled in by the customer (an
   approval, a document number), or left empty.
3. **The project records it, the template has no place.** For each: into which existing
   place and in which form, into an appendix if the customer allows one, or only in the
   project's own document.

Nothing is dropped or invented silently. A decision nobody present can make goes to the
decision register and is written into the process as open.

### What is filled in after the document is handed over

Some places are not filled when the document is written but later, by someone else: the
result, date and tester of each check in a test specification, a measured value, the
verdict and signature of an acceptance, an approval stamp. Find them in the template and
ask the user for each kind, before the process is written:

- **Where is it recorded first?** In the project's own document (the test specifications
  here take results in the browser, keep earlier runs and feed the acceptance overview),
  or in the customer's file.
- **How does it reach the other one?** Recorded here: the process says when the customer's
  file is filled from the source again (after each run, or once at the end). Recorded in
  the customer's file: the process says who reports the results back and that they are
  entered into the source with the skill of that document; until then the project's
  document and everything built on it (the overview of the acceptance test, what
  `find-dev-docs` reports as tested) shows the test as not run.
- **Or is the customer's file the only record?** Then say so in the process, and tell the
  user what the project's document no longer shows.

Two records kept by hand drift apart. Settle one as the first, in writing.

## 5. Write the process

Fill `docs/formats/<id>/process.md`. It is written for an AI in a later session that has
never seen this conversation and must be able to write the file from it without looking at
the template's meaning again. Each section keeps its marker line; the headings follow the
language of the project.

| Section | What it holds |
|---|---|
| Head | Customer, kind of document, the template folder, the state (`draft`, `trial`, `agreed`), who agreed and when |
| Overview | The file: type, which template it is a copy of, the unit of a file (one per screen, one for all), the file name rule, where it is kept, and which source file the fields below belong to |
| How the file is written | The tool, what was checked in step 3, and the rules that hold everywhere: line breaks inside a cell, dates, wording, what may and may not be changed in the template |
| **What is written where** | **The bulk.** One table per sheet or chapter: place, name of the box, what is written, source field, form. For a repeating table: header row, first data row, prepared rows, every column, the order of the rows, and what to do when the rows run out. For pictures: the range, which file, how it is fitted |
| What the template asks and the project does not record | The decisions of list 2, by place |
| What the project records and the template has no place for | The decisions of list 3 |
| What is filled in after the hand-over | For each kind (results, verdict, approval): where it is recorded first, and how and when it reaches the other document |
| Writing order | The steps in order, from the source being ready to the file being complete |
| Check after writing | What to compare in the file against the source: counts of rows, numbers matching the picture, references that must resolve, places that must stay empty or untouched |
| When the source changes | Which places are written again and how the revision history of the file is kept |
| Open points | What still waits, each with its id in the decision register |
| History | Changes to this process |

Write "What is written where" so that it decides every cell. "Describe the item" decides
nothing. "Column J: one per line: the rules, then `Choices: ...`, then `Check: rule
(when)`; empty when there is none" does.

Check the file:

```bash
python3 <skill-dir>/scripts/formats.py check docs/formats/<id>
python3 <skill-dir>/scripts/formats.py list           # every format and what it applies to
```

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
