# components.json

The components this product uses, each with the rule for when it is used. Read it before you write or change `components.json`.

## Components

`components.json` lists the components **this product uses**, each with the rule for when
it is used:

```json
[
  { "kind": "button", "use": "One primary button per screen, for the action the screen exists for. Delete is always the danger button." },
  { "kind": "table",  "use": "Lists in the admin site. Amounts are right-aligned." }
]
```

Kinds: `button`, `link`, `field`, `input`, `select`, `textarea`, `checkbox`, `radio`,
`table`, `card`, `tabs`, `alert`, `toast`, `badge`, `modal`, `pagination`, `breadcrumb`, `toolbar`,
`empty`.

These are what a form, a list and a message are made of. What the product is made of
besides is listed as a component of the project's own (below).

How a message reaches the user is decided here, once, in the `use` of `field` (errors of
one item), `alert` (at the top of the content), `toast` and `modal`: which kind of message
goes which way. The screen designs then only say which way each message is shown.

A component may say how it looks in this product, where products differ, with `look`:

| Component | `look` | Is |
|---|---|---|
| `card` | `ruled` | The title stands in its own strip, with a line under it |
| `badge` | `solid` | Filled with the colour, light text (the default has a light background and a border) |
| `table` | `boxed` | A border around the table, a shaded header row, cells centred vertically |
| `select` | `unfold` | An up-and-down mark at the right instead of the down arrow. Another mark: `.ui-select{--ui-select-arrow:var(--ui-icon-<name>)}` in `extra.css`, with an icon of `icons.json` |
| `modal` | `centered` | The dialog stands in the middle of the page (the default is near the top) |

The look of `card` is the default for every card of the product; one card that differs
says so on its own block in the screen (`"rule": false`).

```json
{ "kind": "badge", "look": "solid", "use": "States of a record. Used and unused are told by the word, not by colour." }
```

**How a component is drawn belongs to the project.** Tokens and looks cover the common
cases. When the product draws a component in a way they cannot say, the project draws that
part itself (see `kit.md`). Do not ask for a new option of the skill, and do not leave a
difference standing because no setting exists for it.

What tokens and looks cannot say about style goes into `source/extra.css`: rules of the product for
the `.ui` classes, added to the end of the style sheet (a lighter label, tighter table
cells, the shape of a page tab). Keep it short and take every value from the product's
code, with a comment naming the file. Every selector starts with a `.ui` class; nothing is
loaded (`@import` and `url(` are refused). An icon is used through its variable,
`var(--ui-icon-<name>)`, which every built-in icon and every icon of `icons.json` has. It is for making the mock-ups of a built product
look like the product. It is not a place to design.

Do not list a component because products usually have it. Start from what the requirements
and processes call for (a list to search needs `toolbar`, `table`, `pagination`, `empty`; a
form needs `field` and its inputs; something that cannot be undone needs `modal`) and add a
kind when a screen first needs it. A product that has no form lists no `field`, and one
that nobody operates lists no `button`. The `use` rule is what keeps two people from
solving the same thing two ways; write it so that it decides a real case.

## Components of the project's own

A product is often made of things that are none of the kinds above: the steps something
goes through, a reading, a place that holds one of several things, a number that is called
out. **Do not force such a thing into a kind above, and do not leave it out because no
kind exists.** List it under a kind you name:

```json
{ "kind": "order_steps", "name": "Order steps",
  "use": "Where an order stands, on the order detail of the shop. An order has five steps at most.",
  "takes": { "steps": "The steps in their order, each with `label`, and with `done` or `current` set to true." },
  "sample": { "steps": [ { "label": "Ordered", "done": true }, { "label": "Paid", "current": true }, { "label": "Shipped" } ] } }
```

- `kind`: a name of your own, in lowercase letters, digits and `_`. It is not a kind above
  and not a word the screen design uses for its items and blocks (`display`, `number`,
  `date`, `form`, `details`, `area`, `stage` and the like); the render says so.
- `name`: what people call it. `use`: the rule, as for every component.
- `takes`: what a screen gives the component besides the label and the value of its item,
  each name with a text that says what it is. Leave it out when a label and a value are
  enough. The guide lists it, so that whoever designs a screen knows what to give.
- `sample`: what the guide draws it with: `label`, `value`, `tone`, `disabled`, and what it
  names under `takes`. A value is a text, a number, `true` or `false`, or a list of those
  or of objects that hold those. Take the sample from this project.

How it is drawn is a part of the same name in `kit.html` (`kit.md`), with its style in
`extra.css`. **Until it has a part it is drawn as a box that carries its name and its
value**, so screens can place the component before anybody drew it. Say so when you show
the guide: the box is a place holder, not a design.

A screen places it as an item whose `kind` is this kind and gives it what it takes under
`with` (the screen design skill, `references/source.md`).

Ask what the product is made of before you list anything, and name the components with
the user's words. A kind is added for a thing the product has, not for a thing a kind of
product is known to have.
