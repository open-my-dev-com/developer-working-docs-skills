---
name: define-ui-design
description: Defines the common UI design of a project once, under docs/design/ui/, so that every screen mock-up made afterwards looks like one product, on whatever it runs. It covers colours, type, spacing, the components in use with the rule for when each is used, and the page frames screens are placed in. Starts from what the customer already has (a brand guide, a Figma file, an existing product, whose values are read from its code and named with their source) and proposes only what that leaves open, for the customer to confirm. Renders a style sheet (ui.css) that the mock-ups are drawn with, and a guide (HTML and Markdown) showing every colour with its text contrast, every component in its states and every frame. Use before screen mock-ups are made, when the user asks for a design system, a style guide, UI tokens or a look for the product, or when mock-ups made so far do not look alike. Not for designing individual screens, and not needed when the customer delivers finished screens from their own design tool.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Common UI design

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

Mock-ups of screens are shown to the customer and pasted into design documents. Made one
by one, they drift: a button is blue on one screen and green on the next, a form has its
labels above on Monday and beside on Tuesday. This skill settles the look once. Everything
after it is assembled from the same parts.

The source is under `docs/design/ui/source/`. Generated from it:

- `ui.css`: the style sheet every mock-up of the project uses,
- `ui.html` and `ui.md`: the guide, to show the customer and to confirm.

## First: where does the design live

Ask, before proposing anything:

| The customer | What this skill does |
|---|---|
| Designs every screen in their own tool (Figma or another) and hands them over | Little. Record the tool and where the files are in `basis` of `project.json` and do not render: with no tokens, components and frames there is no guide to make. Screens are taken from there; mock-ups are not made. Stop unless mock-ups are wanted as well |
| Has a brand guide, a design system or an existing product, but wants mock-ups from the project | Take colours, typeface and component style from it, name the source on each value, and propose only what it leaves open |
| Has nothing | Propose the whole, plainly as a proposal, and have the customer confirm it |

### When the product is already built

A product that runs already has its design: it is in the code. **Read `references/built-product.md` before you
propose anything, and propose only what the code leaves open.**

## What the product is shown on

Before colours and components, settle what the product is shown on and how a person
operates it. **Ask. Do not take a screen on a desk, a pointer and a keyboard for granted,**
and do not take any other kind of product for granted in their place. The rest of the
design follows from the answers:

| Ask | It decides |
|---|---|
| What it is shown on and how large that is: one surface or several, a size that is fixed or one that varies | The frames and their size (`references/frames.md`) |
| From how far it is read, and in what light | The size of type, and how much contrast is enough (`references/tokens.md`) |
| How a person operates it: with what, how precisely, or not at all | The height of what is pressed, and which components the product has at all |
| Whether the surfaces differ in any of this | Whether a frame gives type and shape of its own, and whether it scrolls (`references/frames.md`) |
| What its screens are made of | Whether the built-in components are enough or the project names its own (`references/components.md`) |

Record the answers in `shown_on` of `project.json`, one entry per surface, in the user's
words. When neither the requirements nor the user can say, it is a requirement that is
missing (see below); do not fill it with what products usually are.

## Settle it in conversation

The design is worked out by talking with the user, the same way the other documents are.
You do not hand over a finished look to accept or reject.

- **Read first.** What the customer gave (the guide, the design file, the existing product)
  and what the requirements and processes say the product is: who uses it, on what it is
  shown, for how long at a time. Something worked on all day at a desk, something opened
  for a minute in the hand and something read in passing from across a room want
  different things.
- **Ask a few things at a time**, the most deciding first: who uses it, on what and how
  (the table above); whether there is a brand to follow; what it should feel like, in their
  words or by products they point to; anything it must not look like. Let each answer
  decide the next question.
- **Show, then ask.** Colours and spacing are hard to judge in words. After the first
  answers render a draft and let the user react to the guide; ask about what they see.
- **Recommend, with the reason and what it costs**, and let the user decide. "A side menu
  suits the admin site because staff move between orders and members all day; it takes a
  fifth of the width." Nothing goes in because products usually have it.
- **Whose answer is it?** The user may speak for the customer, pass on what the customer
  said, or give their own taste. Ask when it matters: a colour the customer chose and a
  colour the developer likes are not the same thing in the guide. Record the customer's
  values with `from`; the rest stays proposed.
- Use `discuss-requirements` for the conversation when it is available, so that what was
  said is on record and can be cited.

### When the requirements turn out to be thin

Working out the look often shows that the requirements do not say something the design
depends on: whether members use it on a phone, whether staff with different roles see
different menus, which languages it must be shown in, whether it has to be usable with a
keyboard or a screen reader, what it is shown on and how it is operated. **Do not decide such a thing as a matter of design.** It is a
requirement that is missing.

Stop on that point, say what is missing and why the design needs it, and have it settled
as a requirement: a requirements conversation with `discuss-requirements`, reflected with
`write-requirements-spec-html`. Then come back and name the requirement where the design
rests on it, in `basis` (`{ "what": "Members order from a phone", "ref": "REQ-COM-004" }`)
or in the `use` of the frame or component concerned. If the answer has to wait, register
the question and list its id under `decisions` at that place; the design goes on around
it. This skill never edits `docs/requirements/`.

A requirement added or changed this way may be named in other documents; `devdocs.py impact
<REQ id>` of `find-dev-docs` lists the places, and each is carried through by the skill that
owns it.

### When the answer is not known yet

Often the user cannot decide on the spot: the brand colour has to come from the customer's
marketing team, the customer has to choose between two proposals. **Never guess and never
drop the question.** Register it with `track-decisions` (a question, or a proposal with its
options; `raised.doc` is `ui`) and list its id under `decisions` at the place it belongs to:

```json
"primary": { "value": "#1f5fbf", "decisions": ["DEC-031"] }
```

`decisions` may sit on a token, a component, a frame, or in `project.json` for something
about the design as a whole. Put in the value you are working with meanwhile, so that the
guide can be drawn; it stays marked as proposed. The guide lists what waits and on whom,
and **the design cannot be confirmed while an item it lists is waiting.** Carry this state
through the whole conversation: at the end, tell the user what is waiting and on whom.

## The source

Only the files under `docs/design/ui/source/` are edited. **Read the file that describes what you are about to
write, every time, and do not write a field from memory.**

| Before you write or change | Read |
|---|---|
| `tokens.json`: colours, type, spacing, and where each value comes from | `references/tokens.md` |
| `components.json`: the components this product uses and the rule for each | `references/components.md` |
| `frames.json`: what surrounds the content of a screen | `references/frames.md` |
| `kit.html`: a part the project draws its own way | `references/kit.md` |
| Any text of the design | `references/language.md` |


## project.json

```json
{
  "title": "Online shop: common UI design",
  "lang": "en",
  "status": "draft",
  "summary": "The colours, type, components and page frames every screen is drawn with.",
  "shown_on": [
    { "what": "The admin site: a desk screen 1280 px wide or more, read at arm's length.", "operated_by": "Staff, with a keyboard and a pointer." },
    { "what": "The shop: a phone 375 px wide, held in the hand.", "operated_by": "Members, by touch with one thumb." }
  ],
  "sample": { "title": "Order list", "label": "Order number", "value": "A-2026-0012", "help": "Shown on the order and on the receipt." },
  "basis": [
    { "what": "Customer brand guide 2026: brand colour and typeface", "ref": "docs/inbox/brand-guide-2026.pdf" },
    { "what": "Everything the guide does not cover is proposed by the project team." }
  ]
}
```

`basis` is required and honest: what the design was taken from, and what was not given and
is therefore proposed. `status` becomes `confirmed`, with `confirmed_by` and
`confirmed_on`, only when the user says the customer agreed.

`shown_on` lists each surface the product is shown on: `what` (the surface, its size, from
how far it is read) and `operated_by` (how a person operates it, or that nobody does). The
render warns while it is missing.

`sample` gives the words the guide draws its components with, so that the customer
confirms a guide that shows their own product. **Take them from the requirements and the
screens of this project, show them to the user, and write what they agree to.** Give
`title`, `label` and `value` first; the others are `placeholder`, `help`, `long`, `error`,
`info`, `success`, `warning`, `save`, `cancel`, `delete`, `more`, `search`, `option`,
`state`, `amount`, `done`, `waiting`, `failed`, `new`, `confirm`, `confirm_text`, `home`,
`empty`, `brand` and `user`. A word that is left out is drawn with a word that belongs to
no product ("Title of the screen"), and the render warns while `title`, `label` or `value`
is missing. Do not fill them with the words of another business, and do not copy the ones
of the example.

## Render and confirm

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/ui            # ui.css, ui.html, ui.md
python3 <skill-dir>/scripts/render_spec.py docs/design/ui --check
```

`<skill-dir>` is the folder this file is in. Python 3, standard library only. Open
`ui.html` and look at it before showing it: every component is drawn in its states, every
frame with sample content. Then tell the user which values come from the customer and
which are proposals, and any contrast that falls short.

The guide is what the customer confirms. After that, a change to a token changes every
mock-up at once, which is the point; make it here, never in a single screen.

## The contract with the mock-ups

Mock-ups are HTML that carries the class `ui` on its outermost element and uses the class
names of `ui.css` and nothing of their own: `ui-button ui-button--primary`, `ui-field`,
`ui-table`, `ui-frame ui-frame--app`, and so on. The guide shows the markup of each
component: search `ui.html` for the class name (`grep -n 'ui-table' ui.html`) and read that
piece only, not the whole file. A mock-up that needs a style which is not there
is a sign that a component or a token is missing: add it here, with its rule, instead of
styling the one screen.

Labels of the guide exist for English, Korean and Japanese; for another language give them
in a `labels` object in `project.json`, using `labels/en.json` as the list of keys.

## Written to be read

People build from this document, so it has to be read, not only complete. Detailed does not
mean long paragraphs: a cell that lists ten things in one run of text is not read, and a
change to one of them cannot be seen.

- One statement per entry: a sentence or two. The renderer refuses a paragraph over 300
  characters in the source.
- Particulars go one by one, as separate entries or list items, not strung together with
  commas and brackets.
- Say a thing once, in the place it belongs, and refer to it from elsewhere.


## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats;
this document is the kind `ui`). When a writing process applies, write and confirm
the source here as always, then make the customer's document by following that
`process.md`. When the customer has a format and no process exists yet, run
`adopt-company-format` first. With no company format, the document rendered here is the
deliverable.

## What not to do

- Do not invent a brand. Propose, mark it as proposed, and get it confirmed.
- Do not take colours from a screenshot by eye when the values can be read.
- Do not write or say that the user asked for a value they did not ask for. A proposal of
  yours is named as yours.
- Do not propose a value the built product already has. Read it from the code and name the
  file; a change to it is a proposal shown beside the present value.
- Do not embed font files or other licensed assets.
- Do not add components or frames no screen needs yet.
- Do not bend the product into the built-in components. What a screen holds that is not a
  form, a list or a message is a component of the project's own (`references/components.md`).
- Do not settle the surface, the distance or the way of operating by what products usually
  are. Ask, and record the answer in `shown_on`.
- Do not edit `ui.css`, `ui.html` or `ui.md`.
