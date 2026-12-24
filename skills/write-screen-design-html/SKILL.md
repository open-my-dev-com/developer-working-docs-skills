---
name: write-screen-design-html
description: Designs the screens of a product under docs/design/screens/, whatever it runs on, from the requirements and a conversation with the user. For each screen it defines what the screen is for, the items it shows and takes in with their rules, the actions with what each does and where it leads, and the messages; and it assembles a realistic mock-up of every screen, in each of its states, from the components of the project's common UI design, so that definition and picture stay the same. A screen that is already built is read from its code and recorded as it is. Where the customer designs screens in their own tool, their pictures and the link are attached instead. Renders one document per screen with the mock-up, an index with the screen list, the flow between screens and the traceability to requirements, and a page and PNG per mock-up. Use for screen design, screen lists and transitions, UI specifications, wireframes or mock-ups. Needs define-ui-design first unless every screen comes from a design tool.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install. A Chromium-based browser is optional, for pictures of the mock-ups.
---

# Screen design

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

One source under `docs/design/screens/source/`, one file per screen. Generated from it:

- `screen/<screen id>/<screen id>.html` and `.md`: **one design document per screen**, in a
  folder of its own: the document
  information (purpose, users, menu path, requirements), who may use it, the picture of the
  screen in each of its states, what happens when it opens, its items, actions, input
  checks, messages, the screens before and after it, what is still open, and the change
  history. In the picture of the default state every item carries a number and every
  action a letter, the same ones as in the tables below it,
- `screens.html` and `screens.md`: the index over them: the screen list, the flow between
  screens, and the traceability to requirements,
- `screen/<screen id>/mock/`: the mock-ups of that screen, each state as a page of its own
  and as a picture (`.marked` is the numbered one; the plain one is for showing the look
  alone).

Everything about one screen is in its folder: hand over or attach `screen/SCR-ORD-030/` and
the document has its pictures with it. The documents show the picture of a mock-up and link
to its page; they do not carry its markup, so a screen document stays short however
elaborate the screen is.

```text
docs/design/screens/
  source/                     the only place that is edited
    project.json
    order(ORD)/SCR-ORD-030.json
  screens.html, screens.md    the index
  screen/
    SCR-ORD-030/
      SCR-ORD-030.html, .md
      mock/
        SCR-ORD-030.png, SCR-ORD-030.marked.png
        SCR-ORD-030-errors.png, SCR-ORD-030-errors.marked.png   (and the .html of each)
```

**A screen is defined once, and its picture is drawn from the definition.** The mock-up is
not sketched separately: it is assembled from the items, actions and messages of the
screen with the components of the common UI design (`docs/design/ui/`, the `define-ui-design`
skill). Change an item and the picture changes with it; no screen has a look of its own.

## Where the pictures come from

Ask first, once for the project:

| The customer | Then |
|---|---|
| Designs the screens in their own tool (Figma or another) | The picture of a screen is theirs. Define the screen here all the same (items, actions, messages, rules: the tool shows how it looks, not what it does), and attach their picture under `design` |
| Wants mock-ups from the project | The common UI design must exist and be rendered first (`define-ui-design`). Mock-ups are assembled from it here |
| Some of each | Decided per screen |

## When the screen is already built

Ask at the start whether the product is built, in full or in part, and say for each screen on the list whether it is
built. **For a built screen, read `references/built-screen.md` before you define it**: such a screen is read from
its code and not designed again, and that file says what to read, what to record and how the mock-up is made to
show the screen that exists.

## The source

Only the files under `docs/design/screens/source/` are edited. **Read the file that describes what you are about
to write, every time, and do not write a field from memory**: after a long session, or when the conversation was
summarized, the details are no longer in front of you.

| Before you write or change | Read |
|---|---|
| A screen file: its items, actions, messages, states, steps of an action, what is shown when, dialogs, a picture from the customer's tool, who confirmed it | `references/source.md` |
| How a screen uses an API, once the API design has it | `references/api-calls.md` |
| The `layout` of a screen | `references/layout.md` |
| `project.json`, or something that holds on every screen (a common message, a common rule, a requirement that needs no screen) | `references/project.md` |
| Any text of a screen | `references/language.md` |

## Nothing is on a screen because screens usually have it

- **A screen** serves requirements and names them. A screen no requirement asks for is a
  proposal for the decision register (`track-decisions`), not a screen.
- **An item or an action** is there because a requirement, a step of a process or a rule
  needs it. Name the requirement on the item or action when it is not the screen's own.
- **A rule** (required, a limit, a format, who may do it) comes from a requirement or from
  the user. Do not add validation because forms usually have it; ask.
- **A message** exists for a case that can happen. For every action ask what can go wrong,
  and what the user is told then.

You may recommend ("staff usually want to search by state as well"), saying what it is for
and what it costs. The user decides.

## Workflow

1. **Read.** The requirements and their acceptance criteria; the business processes
   (`docs/processes/`): a step done in the new system by a person is done on some screen;
   the database design if it exists, for where data comes from; the common UI design; the
   waiting items of the decision register. For a screen that is already built, its code
   (`references/built-screen.md`).
2. **List the screens.** Go through the processes step by step and the requirements one by
   one and say on which screen each is done. Show the user the list with what each screen
   is for before detailing any. One screen, one purpose.
3. **Detail one screen at a time**, with the user: who uses it and how they get there; the
   items; the actions, each with what it does, under which condition, where it leads and
   what happens otherwise; the messages; the states worth showing (empty, error, refused).
4. **Lay it out** from blocks (`references/layout.md`), render, and look at the mock-up together. Ask about
   what is seen. Use `discuss-requirements` for the conversation when it is available.
5. **Confirm screen by screen.** Set `status` to `confirmed` with `confirmed_by` and
   `confirmed_on` only when the user says so and nothing on the screen still waits. Then
   record what it was confirmed against (see "When a requirement changed").

### When the requirements do not say enough

Laying out a screen shows what the requirements leave out: which fields are required, what
the list is sorted by, who may see the button, what happens when the action fails. That is
normal: some gaps only show when the work is done in earnest. Going back is part of the
work, not a failure of it, and it follows one path:

1. **Stop on that point.** Do not settle it here as a matter of layout; what must be true
   whichever way the screen is drawn is a requirement. Go on with what does not depend on it.
2. **Have it settled as a requirement.** A requirements conversation with
   `discuss-requirements`, saying which place raised it (`SCR-ORD-020`, item `reason`), then
   reflected with `write-requirements-spec-html`. This skill never edits
   `docs/requirements/`.
3. **If nobody can answer yet**, register the question (`track-decisions`, `raised.doc` is
   `screen`) and list its id under `decisions` on the screen, the item or the action. Put in
   what you are working with meanwhile so that the mock-up can be drawn; the place shows the
   question, and the screen cannot be confirmed while it waits.
4. **Come back and cite it.** The item or action names the requirement id.
5. **Look at what else it touches**: `devdocs.py impact <REQ id>` of `find-dev-docs`.

A component the common UI design does not list is a gap of the same kind on the design
side. The renderer refuses a block or item whose component is missing: add the component
there, with the rule for its use, and render the UI design again. Do not style one screen.

## Render

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/screens              # everything
python3 <skill-dir>/scripts/render_spec.py docs/design/screens --check      # validate only
python3 <skill-dir>/scripts/render_spec.py docs/design/screens --no-images  # no PNGs
```

Python 3, standard library only. The PNGs are taken with a Chromium-based browser (Chrome,
Edge, Chromium) when one is installed, at the full height of the mock-up. Without one the
mock pages are still written, the screen documents show them in a frame instead of as a
picture, and they can be opened and captured by hand. Look at every mock-up before showing it: a picture is
believed more readily than a table, so a wrong one does more harm.

Tell the user what was added and changed by screen id, what waits and on whom, which
functional requirements have no screen yet, and that a mock-up shows the intended look,
not a working screen.

## When a requirement changed

A screen rests on the requirements it names. When one changes or is retired after the
screen was confirmed, `find-dev-docs` lists the screen (`devdocs.py impact <REQ id>`,
`devdocs.py stale`). Carry the change through: read what changed, decide with the user
what on the screen has to change, change the definition (the mock-up follows), render, and
have the user confirm the screen again. A screen that is still right needs no edit but
does need the user's word; never move a confirmation date on your own.

**Whenever a screen is confirmed, the first time too**, record what it was confirmed
against, if `find-dev-docs` is available:

```bash
python3 <find-dev-docs skill dir>/scripts/devdocs.py seen screen SCR-ORD-020
```


## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats; this document is the kind `screen`).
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
- A cell is a fact, not a story. Write what the builder must do or see, in a short phrase
  ("Stays.", "Dialog: closed"), not why the design came to be so and not what the API
  already says of itself. What an answer of an API means is in the API design; the screen
  shows its status, code and short title and says only what the screen does.
- The state of several parts is a list, one part to a line with its state (`waiting` and
  `after` take a list): "Dialog: closed", "Reason: kept, can be changed".
- An id of another document is never left alone. The renderer writes the name with the
  id in brackets, "Order list (SCR-ORD-010)", wherever a screen, an API, a requirement or
  a register item is named, in running text as well. Write only the id in the source; do
  not type the name beside it, it would go stale.
- A screen that serves a single requirement says so once, in its basics; the renderer
  does not print that requirement again on its items, actions and checks.

## What not to do

- Do not draw a screen by hand or style one screen on its own.
- Do not add items, rules or messages nobody asked for; recommend, and let the user decide.
- Do not put real personal data into samples.
- Do not put a capture of the running product in place of a mock-up.
- Do not draw a built screen from its name. Read its code first, record it in `built`, and
  compare the mock-up with it before saying the screen is done.
- Do not confirm a screen yourself, and do not edit the requirements or the UI design from here.
- Do not put several screens into one document, and do not edit `screens.html`,
  `screens.md` or anything under `screen/`.
