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

A screen that exists in the code is **read, not designed again**. The design of a built
screen records what the screen has; the mock-up shows that screen, not a screen of the same
name that you imagine. Ask at the start whether the product is built, in full or in part,
and for each screen on the list say whether it is built.

For a built screen, before writing its file:

1. **Find its code**: the file the screen is built in (a page, a view, a window, a scene),
   the components it is built from, the calls it makes, the lists of values it offers. Read these files yourself. A summary from a worker
   ("the list pages share a search panel") gives the rules, not this screen's items; check
   each screen against its own files.
2. **Take from the code, one by one**: everything the screen shows, in the order it shows
   it; everything a user can change, with its way of working (for a search condition, how
   it matches; for a table, every column in order); every action, whatever starts it (a
   button, an icon in a row, a key, a gesture); the title and the text under it; every closed list of values with the values as
   they are in the code or in the code definitions; the messages; what is hidden or
   disabled under which condition.
   **For every item a user types into or sets, read its rules from the code, in every
   place that holds one. A product with a server and a database has three; another product
   has the same question in its own places (the screen, whatever receives the value,
   wherever it is kept):**

   | Place | What it holds |
   |---|---|
   | The checks of the screen itself (the validation of the form, the handlers of the screen) | Required, length, the characters allowed, a pattern, a range, what depends on another item |
   | What receives the value (a server's request type and its validation, or the function or program it is handed to) | The same, as that side enforces it; often stricter or simply different |
   | Where the value is kept (a column, a file, a setting) | The type and the length that can be kept at all |

   **Write the rule, not the report of how you found it.** `rules` says what the item
   accepts, in the words of someone who uses or tests the screen: one fact per line, short.

   | Write | Do not write |
   |---|---|
   | Required. | The form checks for one character or more and the server only for a non-empty text, so one space passes (`order.schema.ts`, `create-order.dto.ts`). |
   | Length: no limit. | Neither the form, the server nor the database limits the length; the column is TEXT (`schema.prisma`). |
   | Characters: no limit. Upper and lower case are different values. | The value is stored as typed, without trimming or changing case, so `ab-1` and `AB-1` are two codes (`orders.service.ts`). |
   | Must not be the same as one that exists, including a deleted one. | A deleted one passes the duplicate check of the server (`findByCode`) but is stopped by the unique index. |

   - No file names, function names, table or column types in a rule. Where the screen was
     read from is said once, in `built.files`.
   - No account of which layer checks what. The reader needs the rule that holds for the
     user. When the layers disagree, the rule that holds in the end is the rule.
   - "No limit" is a rule and is written ("Length: no limit."), so that an empty `rules`
     never has to be read as "anything goes". The renderer reports a typed item of a built
     screen that states no rule.
   - **What looks wrong or undecided is a question, not a rule.** A space passing as a
     value, two codes that differ only in case, a code of a deleted record that cannot be
     used again, a field that surely should have a limit and has none: each goes to the
     decision register as a question for the user (`track-decisions`), with what the code
     does now and the options. The item names the question in `decisions`. The rule in the
     screen design stays what the product does today until the user decides.

3. **List the parts first, then write the screen from the list.** A mock-up of a built
   screen may differ in small things (a spacing, a weight). It may not lack something the
   screen has, and it may not show something the screen does not have. The list is what
   makes that checkable:

   ```json
   "built": { "files": ["frontend/src/pages/orders/OrderListPage.tsx"], "read_on": "2026-12-14",
     "parts": [
       { "what": "Search condition: order number, with the way of matching", "at": "item:q_no" },
       { "what": "Row action: open the order (eye icon)", "at": "action:open" },
       { "what": "Line under the title saying what the screen is for", "at": "layout" },
       { "what": "Tabs of the open screens", "at": "frame" },
       { "what": "The header row stays while the list scrolls", "at": "none", "why": "A mock-up does not scroll." } ],
     "added": ["q_region"],
     "differs": ["The design adds a filter by region (REQ-ORD-012); the built screen has none."] }
   ```

   - `parts`: **everything the built screen shows**, read from its code one by one, top to
     bottom: every search condition, every column, every button and icon, every text, every
     control above and below a list, every part of a dialog. One entry each. `at` says
     where the design has it: `item:<key>`, `action:<key>`, `message:<key>`, `layout` for
     something a block draws (a note under the title, the number of rows), `frame` for
     something of the frame, or `none` with `why` when the skills cannot draw it.
   - `added`: keys of items and actions the design adds to the built screen, each explained
     in `differs` with the requirement or decision that asks for it.
   - `files` are paths from the project root.
   - The renderer checks both ways. A part that names an item or action the screen does not
     define is refused. An item or action in the layout that no part names and `added` does
     not list is refused: either the built screen has it and the part is missing, or it was
     made up and comes out. A part with `at: none` is shown in the document and reported, so
     that the user knows what the mock-up lacks.
   - Do not shorten the list to make it pass. Count the parts against the code before
     rendering: the columns of the table in the code and in `parts` are the same number.
4. **Use what the product has.** A search panel with a title that folds is a `card` with
   `fold`; the row above a list with the number of rows and the small controls is a
   `toolbar` with `text`, `plain` and `labels: false`; a tree is a `table` with `levels`;
   a dialog with a line under its title and a close mark is a `modal` with `note` and
   `close`. Draw what is there. Do not flatten it to the simplest block.
5. **Compare after rendering.** Put the mock-up next to the built screen (the running page
   when the user can show it or a browser is available in this session, otherwise the code
   again) and go through search conditions, columns, values, actions and texts. Tell the
   user every difference found. A difference is either corrected in the design or, when the
   user wants the change, written into `differs`. Do not report the screen as done before
   this comparison.

**A built screen is drawn as a mock-up, like any other.** Do not offer a capture of the
running screen as its design picture, and do not ask the user to choose between captures
and mock-ups. A capture cannot be changed when a requirement changes, shows one state
with whatever data happened to be there, and needs the product running and a login; the
design has to be something the next change is made on. Attaching pictures (`design`) is
for screens the customer designs in their own tool. A running page may be looked at to
compare, when the user offers it; the design does not depend on it.

**What cannot be drawn is drawn by a part, not left out.** When the product shows something
no block or item draws (a handle on a column header, a user box with a picture), do not
write it off with `at: none` at once. The common UI design can draw any component its own
way through its kit (`define-ui-design`, "The kit"): write the part there, render the UI
design, and draw the screen again. `at: none` is for what a still picture cannot show
(scrolling, a hover).

**The first built screen is the reference.** Before the other screens, take one built
screen that has the usual parts (a list with search, and its dialog for a new entry), draw
it, and show the user the mock-up beside the real page. Go on only when the user says the
two look alike. What still differs is settled in the common UI design first (the frame,
the tokens, the `look` of components, `extra.css`), then rendered again; it is not patched
on one screen. When something cannot be drawn with what the skills offer, say so plainly
with the list of what differs, and do not call the mock-up the same.

What the code does not settle (why a column is there, who may use a button) is asked, as
for any screen. A built item that no requirement asks for is not dropped and not given an
invented reason: it is recorded as built and raised with the user, the same way
`extract-requirements` treats a function whose purpose is not known.

The values in a mock-up of a built screen are the product's own where they are not about
people: the names of the types, states and codes come from the code. Made-up values are
for personal data only (names, phone numbers, addresses).

Opening a running page that needs a login is the user's decision: ask, use only an account
they name, and never write the password anywhere. Screenshots of a running page go under
`docs/local/`.

## When an action needs its steps

`does` is one sentence and is enough for an action that does one thing on this screen
(clears the conditions, closes the dialog). Write `steps` when a developer could build it
two ways from the sentence. That is the case whenever the action:

- **hands over to something outside the screen and waits for it**: another window, a
  service of another company, a file chooser, a scanner. Say what is opened and how, what
  comes back and in what form, which items of this screen each returned value fills, and
  what happens when the user closes it without choosing or it does not answer.
- **changes several items at once**, or changes what other items allow (a choice that
  empties and locks three fields).
- **calls more than once**, or has to finish one thing before the next.
- **can end in more than one way** the user sees differently.

"Opens the postcode service and fills the postcode and address with the chosen one" is a
`does`. Its steps are: the window of the service opens over the screen; the user searches
and picks an address; the service returns the postcode and the road address; the screen
puts them into `postcode` and `address`, leaves `address_detail` empty and moves the cursor
there; closing the window without picking changes nothing. Each of those is something the
developer would otherwise have to guess or ask.

Not every action needs this. An action that only needs `does` and gets five steps of
padding is as wrong as the one above with none.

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
   (see "When the screen is already built").
2. **List the screens.** Go through the processes step by step and the requirements one by
   one and say on which screen each is done. Show the user the list with what each screen
   is for before detailing any. One screen, one purpose.
3. **Detail one screen at a time**, with the user: who uses it and how they get there; the
   items; the actions, each with what it does, under which condition, where it leads and
   what happens otherwise; the messages; the states worth showing (empty, error, refused).
4. **Lay it out** from blocks (below), render, and look at the mock-up together. Ask about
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

## A screen file

`docs/design/screens/source/<area folder>(<AREA>)/SCR-<AREA>-<NNN>.json`. Areas are those of the
requirements. `render_spec.py docs/design/screens --next-id ORD` gives the next free id; ids step
by ten so that a screen can be put between two later. An id is never reused.

```json
{
  "id": "SCR-ORD-020",
  "name": "Order detail",
  "status": "draft",
  "frame": "admin",
  "nav": "Orders",
  "purpose": "Staff see one order and cancel it while that is still allowed.",
  "actors": ["Staff"],
  "entry": "Order list",
  "requirements": ["REQ-ADM-001", "REQ-ORD-002"],
  "items": [
    { "key": "no", "label": "Order number", "kind": "display", "sample": "A-2026-0012", "source": "order.order_no" },
    { "key": "reason", "label": "Reason for cancelling", "kind": "textarea",
      "rules": ["Required when staff cancel."], "requirements": ["REQ-ORD-002"], "decisions": ["DEC-041"] }
  ],
  "actions": [
    { "key": "cancel", "label": "Cancel the order", "style": "danger",
      "does": "Cancels the order and refunds the payment in full.",
      "condition": "Picking has not started.",
      "to": "SCR-ORD-010", "messages": ["done"],
      "otherwise": [ { "when": "Picking has started", "stays": "Stays here with the message" } ],
      "requirements": ["REQ-ORD-002"] }
  ],
  "messages": [
    { "key": "done", "tone": "success", "text": "The order was cancelled.", "when": "After cancelling." },
    { "key": "late", "tone": "danger", "text": "This order can no longer be cancelled: picking has started.", "when": "Cancel is refused." }
  ],
  "layout": [
    { "type": "breadcrumb", "path": ["Orders", "A-2026-0012"] },
    { "type": "heading", "text": "Order A-2026-0012" },
    { "type": "card", "title": "Order", "blocks": [ { "type": "details", "items": ["no"] } ] },
    { "type": "card", "title": "Cancel", "blocks": [
        { "type": "form", "fields": ["reason"] },
        { "type": "actions", "align": "end", "actions": ["cancel"] } ] }
  ],
  "states": [ { "key": "refused", "name": "Cancel refused", "show": ["late"] } ]
}
```

- `frame`: a frame of the common UI design; `nav`: the menu entry that is current.
- An action may carry `icon` (a name from the icon set of the common UI design). A button
  shows the icon before its label; in the row of a table the icon is shown alone, with the
  label as its tooltip. Use it where the product uses icons, not to decorate.
- A `select` shows its `sample`; with no sample it shows its `placeholder`, greyed. A state
  may list selects under `open` (`"open": ["kind"]`) to draw them with their list open.
- A `badge` item takes any `tone`. `info`, `success`, `warning`, `danger` and `plain` have
  colours; another name (`"tone": "violet"`) is given its colour in the common UI design
  (`.ui-badge--violet` in `extra.css`).
- A screen shown as a dialog (`shown_as: modal`) may carry `title`, `note`, `close` and
  `width`, like a `modal` block.
- An input may carry `lead`: a choice joined to the front of the input, such as how the
  text is matched or a unit (`"lead": ["contains", "starts with", "is"]`; the first is the
  one shown).
- A `table` block with `actions` puts them in the last column; `"actions_at": "start"`
  puts them in the first, and `actions_label` names that column. A column item with
  `"sort": true` shows that the list can be sorted by it. An action with `icon` and
  `"icon_only": true` is drawn as the icon alone outside a table as well (previous and next).
- `built`: for a screen that is already built, the files it was read from, the date, the
  list of its parts, and where the design departs from it on purpose (see "When the screen
  is already built"). The document shows it under the basic facts.
- `path`: where the screen is reached in the menu, as the user sees it. `processes`: the
  ids of the business process steps this screen serves.
- `access`: who may use the screen and what each may do (`who`, `can`, `note`). Write it
  only from what the requirements or the user say; who may do what is a requirement, not a
  design choice.
- `opening`: what happens when the screen opens, in order: what is read, what is shown or
  hidden under which condition, where the cursor starts.
- `notes`: what a developer must know and no table holds.
- **Items.** `kind` is `display`, `input`, `password`, `number`, `date`, `select`,
  `textarea`, `checkbox`, `radio`, `badge` or `link`. `required`, `rules` (sentences),
  `options` or `options_from` for a choice, `source` (the entity and attribute of the
  database design it shows or fills, written `entity.attribute` with the keys of that
  design, such as `order.order_no`; the renderer warns when the database design has no
  such entity or attribute), `help`, `placeholder`, `readonly`. `sample` is what
  the mock-up shows; `samples` gives a different value per row of a table. Use made-up but
  believable values, never real people's data. A value of a closed list (a type, a state)
  is never made up: it is a code of the code definitions, or of the code when the screen is
  built.
  For the items table also: `io` (`in`, `out` or `both`; display kinds count as `out` and
  the others as `in` when it is absent), `type` and `length` (what is accepted, such as
  `text` and `200`; `type` is `text`, `integer`, `decimal`, `date`, `datetime` or `digits`,
  which the document shows in its own language, or other words written in that language), `default` (the value when the screen opens), `format` (how a value is
  shown or entered), `editable` (when it can be changed, if not always) and `note`.
  An item that shows or offers a value of a closed list points to its code set:
  `"code_set": "order_status"` (a set of the code definitions under `docs/design/codes/`,
  the `write-code-definitions-html` skill). The word shown for each code is the `name` in
  the set, so the builder who receives `PAID` does not make up the word and no screen words
  it differently from another. What stays on the screen is presentation only: for a badge,
  `values` gives the `tone` per code (`{ "code": "PAID", "tone": "info" }`) and no `label`.
  A `select`, `radio` or `checkbox` with `code_set` offers the values in use; `options` then
  lists only choices that are not values of the set, such as `All`, and they come first. A
  display item also covers retired values, since old data still has them.
  The renderer refuses a set or a code that does not exist and a `label` next to `code_set`.
  An item whose `source` is a database attribute with a code set must point to the same set,
  and an item that lists codes and labels itself is refused once the project has code
  definitions or the screen is confirmed. If the set is missing, write it with that skill
  first, then render the code definitions again after pointing to it.
- **Actions.** `style` is `primary`, `default`, `danger` or `quiet`. `does` says what
  happens; `condition` when it is allowed; `to` the screen it leads to; `otherwise` the
  other outcomes (`when`, and `to` or `stays`); `messages` what is shown. An action that is
  not a button says in `trigger` what starts it (opening the screen, a timer).
  `steps` lists what happens in order when one sentence is not enough (see "When an action
  needs its steps"), and `calls` what is
  called outside the screen that is not an API of the API design (another system). An API
  call is written as described under "API calls" below.
- **Messages.** `tone` is `info`, `success`, `warning` or `danger`. `where` says how the
  message is shown: `field` (under the item it is about), `top` (at the top of the
  content), `toast` (floats and disappears) or `dialog` (the user must acknowledge it).
  Which kind of message is shown which way is a rule of the common UI design (the `use` of
  `field`, `alert`, `toast` and `modal` there), not a choice per screen; a way whose
  component the UI design does not list is refused. Without `where`, a message of a check
  counts as `field` and any other as `top`.
- **Checks.** `checks` lists the input checks of the screen: `key`, `items` (the items
  checked), `rule` (what must hold, as a sentence), `when` (on leaving the field, on which
  action), `message` (the message shown when it fails) and `requirements`. An action names
  in its own `checks` the ones it runs. When the API checks the same thing, do not write the
  rule a second time: `"same_as": { "api": "API-ORD-021", "field": "reason" }` in place of
  `rule` shows the rule of that request item of the API design, so the two cannot differ.
- `history`: the changes to this screen's design, folded above the basics of its document:
  `date`, `by`, `kind` (`new` for the first entry, `change` after it) and `changes`, a list
  with one short line per thing changed, naming the item, action or part (`"Action `edit`
  added."`). The number of entries is the version of the document. Add an entry whenever
  the definition changes after it was first shown.
- **States.** The default state is always drawn. Add a state for each other look worth
  showing: `show` lists the messages displayed (each the way its `where` says), `errors`
  maps an item to the message shown on it, `empty` shows tables without rows, `tab` names
  the tab that is open, and a `modal` block appears in the states its `in_states` lists.
  Every state is drawn twice, plain and numbered, so an item that only shows in a dialog
  or on a second tab carries its number in the picture of that state.

### What is shown when

A screen that shows a record looks different while it loads, when loading failed, and in
each state of the record. `opening` cannot hold that; a table can:

```json
"shows": {
  "by": { "api": "API-ORD-020", "field": "status" },
  "cases": [
    { "key": "loading", "name": "Loading", "when": "Until API-ORD-020 answers." },
    { "key": "failed", "name": "Could not load", "when": "API-ORD-020 failed or did not answer." },
    { "key": "paid", "name": "Paid", "values": ["PAID"] },
    { "key": "moving", "name": "Picking or shipped", "values": ["PICKING", "SHIPPED"] },
    { "key": "cancelled", "name": "Cancelled", "values": ["CANCELLED"] } ],
  "parts": [
    { "area": "Cancel", "in": { "loading": "hidden", "failed": "hidden", "paid": "shown", "moving": "hidden", "cancelled": "hidden" } },
    { "action": "edit", "in": { "loading": "disabled", "failed": "hidden", "paid": "shown", "moving": "shown", "cancelled": "hidden" } } ]
}
```

- `cases`: the conditions the screen can be in. A case is a sentence (`when`) or the codes
  of the field named in `by` (`values`), written as the API gives them, not as the screen
  words them. With an API design, every code of that field must fall in a case.
- `parts`: an `area` (the title of a card, tab or dialog that directly holds an item or an
  action; one inside another is written as the path, `Tab > Card`), an `item` or an `action`, with
  what it is in every case: `shown`, `hidden`, `disabled`, `readonly` or `placeholder`.
  List the parts that change; a part not listed is always shown. `note` for what the table
  cannot say.
- Write it when anything on the screen depends on a state. A screen that always looks the
  same needs none. Whether a button is hidden or disabled when it cannot be used is the
  user's decision or a rule of the common UI design; ask, do not pick.

Fill a field only with what has been said or decided. A length, a format or a default
nobody stated is a question for the user or an entry in the decision register, not a
value to guess: an empty cell in the table is correct and shows what is still open.

Every item and every action must be placed in the layout; the renderer refuses a
definition with something that is on no screen, and a layout that names something
undefined.

### API calls

Once the API design (`docs/design/api/`) has the API, the screen says how it uses it:
which API a load or an action calls, what it sends from which item, how long it waits, and
for **every** answer of the API what the screen does, which message it shows and what the
screen is like afterwards (`to`, or `after` as "part: state" lines). **Read
`references/api-calls.md` before writing `loads` or an action's `api`**: it has the
fields, an example and what the renderer checks against the API design.

### Layout blocks

From top to bottom, `layout` lists blocks:

| `type` | Shows | Fields |
|---|---|---|
| `heading` | The title, with buttons beside it | `text`, `level` (1 or 2), `actions`, `note` (the line under the title) |
| `text` | A sentence | `text`, `muted` |
| `alert` | A message that is always there | `message` (a message key), or `text` and `tone` |
| `breadcrumb` | Where the screen is | `path` |
| `tabs` | Tabs, and what each shows | `tabs`, `current`, `panels` (the blocks of each tab, by its name) |
| `toolbar` | Conditions or small controls in a row | `fields`, `actions`, `text` (shown at the left, such as the number of rows), `plain` (no box), `labels` (`false` for controls that need no label), `actions_at` (`start`), `order` (fields and actions mixed, by key) |
| `form` | Input items with labels | `fields`, `columns_count`, `wide` (fields that take a whole row) |
| `details` | Items shown as label and value | `items`, `columns_count` |
| `table` | A list; a column whose item is an input kind is drawn as an input in every row | `columns` (item keys), `actions` (per row), `actions_at`, `actions_label`, `rows`, `empty_text`, `levels` (a tree: the depth of each row, from 0) |
| `card` | A bordered group | `title`, `blocks`, `fold` (`true` when it can be folded away), `rule` (`true` or `false` when this card differs from the look of cards: a line under its title) |
| `actions` | A row of buttons | `actions`, `align` (`end`, `between`) |
| `pagination`, `empty` | Paging (`style`: `arrows` for previous and next only); an empty state | `text` for `empty` |
| `area` | A named place for what no block draws: a view of something moving or drawn (a map, a chart, a preview, a scene), a picture, a region another program fills. Say what is there in `name`, and what matters about it in `note` | `name`, `note`, `height` (pixels), `blocks` (what is shown inside it) |
| `stage` | A surface of a fixed shape on which things are placed, not stacked: a full-screen view with things over it, a display, a dashboard wall | `ratio` (`16:9`), `regions`: each has `at` (`top-left`, `top`, `top-right`, `left`, `center`, `right`, `bottom-left`, `bottom`, `bottom-right`, `fill`), `blocks`, and optionally `width`, `height` (`30%`, `240px`) and `name` |
| `modal` | A dialog over the whole screen | `title`, `note`, `close` (`true` for a close mark), `blocks`, `in_states` (the states it shows in), `width` |

**Stacked or placed.** Most screens are read from top to bottom, and the blocks above are
enough. Use a `stage` when where a thing sits is part of the design: a view that fills the
screen with a few things at its edges, a display read from a distance, a screen whose
shape is fixed. Put the same blocks into its regions; items and actions keep their
numbers. A region `at` `fill` covers the whole stage and is written first; the others
sit over it. Apart from that, keep regions clear of each other (give them a `width`): the
renderer does not know where two of them meet, so look at the picture. Use an `area` for the part no block can draw, and write the items a user reads or
changes inside it as items all the same, in blocks inside the area. Give the screen its
own `width` and `height` (pixels) when it is not the size of its frame.

**What starts an action** is not always a button. An action that is started by a key, a
gesture, a controller, a voice command, a sensor, a timer or the opening of the screen
says so in `trigger`, and is then placed in no block.

Items and actions are numbered in the order the layout shows them, and the items table is
grouped by where they are (tab, card, dialog), so a screen with many items still reads
from top to bottom.

### Dialogs and other sub-screens

| The dialog | Where it is defined |
|---|---|
| Belongs to one screen and only confirms or asks for a little more (confirm a delete, give a reason) | A `modal` block of that screen, with a state that shows it. Its items and actions are items and actions of the screen |
| Is used from several screens, or has a search, a list or steps of its own (find a product, find an address) | A screen of its own with `"shown_as": "modal"`, and `over` naming the screen drawn behind it in the picture. It gets its own id and document; the screens that open it lead to it with `to` |

A screen shown as a dialog says what it hands back in the `does` of the action that closes
it, and knows nothing of the screen that opened it.

### Messages common to all screens

What can happen on any screen (the session ended, the server failed, no permission) is
written once in `project.json` under `messages` (`key`, `tone`, `where`, `text`, `when`,
`then`: what happens after) and shown in the index. Do not repeat it per screen. Like
everything else it comes from the requirements or from the user, not from habit.

### Rules common to all screens

What a builder would otherwise ask on every screen is settled once in `project.json`:

```json
"wait_seconds": 10,
"rules": [
  { "title": "Dates and times", "rule": "Shown in the time of Korea (UTC+9), whatever the offset of the value received." },
  { "title": "A message after moving", "rule": "When an action leads to another screen, its message is shown on that screen." } ]
```

Typical matters: the time zone dates are shown in, where the message of an action appears
when the action leads to another screen, what the address of a screen carries so that it
can be loaded again, how long a screen waits for an API. How a thing looks (which
component shows a message, what a confirming dialog looks like) is not written here but
in the common UI design. Ask the user for each rule; when a screen raises such a question
for the first time, settle it here and not on that screen.

## A screen from the customer's design tool

```json
"design": { "source": "figma", "tool": "Figma", "ref": "https://www.figma.com/design/...", "files": ["SCR-ORD-020.png"] }
```

`source` is `figma` or `image`. `files` are pictures exported from the tool, placed beside
the screen file; `ref` is the link. No mock-up is assembled for such a screen and it needs
no `frame` or `layout`; items, actions and messages are defined as for any screen. Export
the picture from the tool, or have the user do it; do not redraw it. When the picture and
the definition differ (a field in one and not in the other), tell the user; do not choose.

When the user wants the mock-ups **made** in the design tool, from the screens designed
here, that is the skill `draw-screens-in-design-tool`: it draws them through a connection
to the tool and writes this `design` entry itself, with `nodes` (the id of the drawing of
each state), `handed_over` (since when the look lives in the tool) and, in `project.json`,
`design_tool` (the file and the ids of shared things). Do not write those by hand, and do
not draw in the tool from this skill.

## project.json

```json
{
  "title": "Online shop: screen design",
  "lang": "en",
  "summary": "The screens of the admin site for orders, and sign-up.",
  "no_screen": [ { "id": "REQ-ADM-009", "reason": "A nightly job; nobody operates it." } ]
}
```

`no_screen` lists functional requirements that need no screen, with the reason; any other
functional requirement no screen serves is reported. `ui_root`, `codes_root`, `requirements_root`,
`decisions_root` only when those documents are not under `docs/`. `labels` for a language
that has no file under `labels/`. `messages`, `rules` and `wait_seconds` are described
under "Messages common to all screens" and "Rules common to all screens".

## Who wrote it, who confirmed it

Each screen keeps its `history` (`date`, `by`, `kind`, `changes`). The document shows "written
by" from the first entry and "last changed by" from the last. `confirmed_by` and
`confirmed_on` say who confirmed the screen as final and when: that is the user, not the
writer.

The Markdown of a screen carries everything the HTML says except the pictures' markers:
opening, items with their rules and sources, each action with its steps, the API calls
with every answer, checks, messages and states. A builder who has only the Markdown can
build the screen.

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

## Language

Write the screens in the language of the product's users and of the project's other
documents. Labels of the document exist for English, Korean and Japanese.

One document, one language. A design in which some sentences are in another language reads
as unfinished, and the reader cannot tell which wording is meant to appear on the screen.
Everything a person reads is in the language of `project.json` (`lang`): names, labels,
messages, rules, conditions, history, samples. What stays as it is: ids, keys, codes, field
names of an API, table and column names, and words the product itself shows in another
language. Material in another language (requirements, an API design, a customer's file) is
taken over in the document's language, not pasted.

The renderer warns about text that is probably in another language: Korean or Japanese
letters in an English document, Japanese letters in a Korean one, a sentence with no letter
of the document's language. It cannot judge wording. A name that stays as it is written (a product, a brand, a term of the customer) is listed under `keep_as_written` in `project.json`, and the warning leaves it alone. So after writing or changing a
document, read the rendered result once only for language, apart from checking the
content: mixed languages, a term written two ways, a sentence translated word for word,
labels that differ from the words of the product. Where the tool can start a separate
agent, give this reading to one that did not write the document, with the rendered
Markdown and the language; correct what it reports in the source and render again. In Claude Code the
plugin brings this reader as the agent `dev-docs:language-reviewer`.

Before the user confirms a design, have it read by someone who has to build from it and
did not write it: what blocks them, what they would have to guess, where two documents
disagree. In Claude Code the plugin brings this reader as the agent
`dev-docs:build-reviewer`; elsewhere start a separate agent with that task. Settle what it
reports with the user before the status becomes `confirmed`.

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
