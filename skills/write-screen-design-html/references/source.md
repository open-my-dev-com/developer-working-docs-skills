# A screen file

Every field of a screen file, with an example: the items, actions, messages and states, when an action needs its steps, what is shown when, API calls, dialogs, a screen that comes from the customer's design tool, and who wrote and confirmed it. Read it before you write or change a screen file.

## Contents

- When an action needs its steps
- A screen file
- A screen from the customer's design tool
- Who wrote it, who confirmed it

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
  list of its parts, and where the design departs from it on purpose (see `built-screen.md`). The document shows it under the basic facts.
- `path`: where the screen is reached in the menu, as the user sees it. `processes`: the
  ids of the business process steps this screen serves.
- `access`: who may use the screen and what each may do (`who`, `can`, `note`). Write it
  only from what the requirements or the user say; who may do what is a requirement, not a
  design choice.
- `opening`: what happens when the screen opens, in order: what is read, what is shown or
  hidden under which condition, where the cursor starts.
- `notes`: what a developer must know and no table holds.
- **Items.** `kind` is `display`, `input`, `password`, `number`, `date`, `select`,
  `textarea`, `checkbox`, `radio`, `badge` or `link`, or the kind of a component of the
  project's own that the common UI design lists (`components.json` there, with a `name`).
  Such an item says in `io` whether the person gives it a value, only reads it or both,
  gives what the component takes under `with` (`"with": { "steps": [ ... ] }`, the names
  under `takes` of the component), and is drawn by the part of the project, or as a box
  with the name of the component while it has no part. When a screen holds something that
  none of the kinds is, do not make it a `display` with a note: have the component added
  to the common UI design first. `required`, `rules` (sentences),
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



### Dialogs and other sub-screens

| The dialog | Where it is defined |
|---|---|
| Belongs to one screen and only confirms or asks for a little more (confirm a delete, give a reason) | A `modal` block of that screen, with a state that shows it. Its items and actions are items and actions of the screen |
| Is used from several screens, or has a search, a list or steps of its own (find a product, find an address) | A screen of its own with `"shown_as": "modal"`, and `over` naming the screen drawn behind it in the picture. It gets its own id and document; the screens that open it lead to it with `to` |

A screen shown as a dialog says what it hands back in the `does` of the action that closes
it, and knows nothing of the screen that opened it.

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

## Who wrote it, who confirmed it

Each screen keeps its `history` (`date`, `by`, `kind`, `changes`). The document shows "written
by" from the first entry and "last changed by" from the last. `confirmed_by` and
`confirmed_on` say who confirmed the screen as final and when: that is the user, not the
writer.

The Markdown of a screen carries everything the HTML says except the pictures' markers:
opening, items with their rules and sources, each action with its steps, the API calls
with every answer, checks, messages and states. A builder who has only the Markdown can
build the screen.
