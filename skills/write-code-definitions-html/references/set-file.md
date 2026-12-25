# Step 2: the file of a set, and changing a set later

Every field of a set and of its values with an example, and what to do when a set that is in use changes. Read it before you write or change a set.

## Contents

- 2. Write the set

## 2. Write the set

One file per set, `docs/design/codes/source/sets/<key>.json`:

```json
{
  "key": "order_status",
  "name": "Order status",
  "nature": "state",
  "areas": ["ORD"],
  "definition": "How far an order has progressed, from payment to shipment or cancellation.",
  "requirements": ["REQ-ORD-001", "REQ-ORD-004"],
  "decisions": [],
  "status": "draft",
  "values": [
    { "code": "PAID", "name": "Paid",
      "meaning": "The payment was received and nothing has been picked yet." },
    { "code": "PICKING", "name": "Picking",
      "meaning": "The warehouse has started collecting the goods." },
    { "code": "SHIPPED", "name": "Shipped",
      "meaning": "The goods were handed to the carrier." },
    { "code": "CANCELLED", "name": "Cancelled",
      "meaning": "The order was cancelled and will not be shipped." }
  ],
  "transitions": [
    { "from": "", "to": "PAID", "when": "The order is placed and the payment succeeds." },
    { "from": "PAID", "to": "PICKING", "when": "A warehouse worker starts picking." },
    { "from": "PICKING", "to": "SHIPPED", "when": "The shipment is registered." },
    { "from": "PAID", "to": "CANCELLED", "when": "The member or staff cancels before picking starts." }
  ],
  "history": [ { "date": "2026-12-11", "change": "New.", "by": "Kim" } ]
}
```

- `key`: lowercase letters, digits and underscores; the file is named after it. It never
  changes once another document points to it.
- `name`: what the list is called, in the language of the project.
- `nature`: what kind of thing the values tell.
  - `state`: where something is in its life. The value changes over time by rules.
  - `classification`: what kind something is. It is given once and normally stays.
  - `reason`: why something happened (a cancellation reason, a rejection reason).
  - `other`: none of these; the definition then says what the values tell.
- `areas`: which parts of the business mainly use the set, as the area codes of the
  requirements specification (`ORD`, `MEM`). More than one is normal: a member status that
  the order area checks before accepting an order is `["MEM", "ORD"]`, the area that owns
  it first. A set the whole system uses takes the common area. The document shows each area
  by its name, lists the sets with their areas, and finds a set by area in the search. Take
  the areas from where the requirements that state the set belong and from where it is
  used; the renderer refuses a code that is not an area of the requirements. A draft
  without `areas` gets a warning and cannot be confirmed.
- `definition`: one or two sentences on what the list expresses and of what.
- `requirements`, `decisions`, `origin` (`{ "name", "ref" }`): where the set comes from. At
  least one of them; a draft without any gets a warning and cannot be confirmed.
- `rule`: optional, a rule on the set as a whole that no single value holds.
- `values`, in the order they are shown and offered. Each has:
  - `code`: the value as programs exchange it (in an API, in code). Text, even for digits.
    **At least two characters**: write `PAID`, not `P`. A one-character value tells a
    reader of a table or a log nothing and is easily mixed up with another, and the saving
    in storage does not matter. The renderer refuses shorter ones.
  - `stored`: only when the database keeps another form than the code, which happens when
    an existing database must be kept as it is. Then every value of the set gives it, and
    the same minimum length holds. When the database stores the code itself, which is the
    normal case, leave `stored` out everywhere. Do not introduce a second form without a
    reason the user gave: one form is easier to keep right.
  - `name`: the word people see on a screen, in a report, in a message.
  - `meaning`: when something has this value, in a sentence a builder can test. Not a
    repetition of the name.
  - `status`: `in_use` (default) or `retired`, with `retired_on`. `note` for anything else a
    builder must know about the value.
- `transitions`, for a `state`: every change that is allowed, as `from`, `to` and `when`.
  `from` is empty for the value something starts with. A change that is not listed is not
  allowed, so list them all, including the ways into an end state. Take them from the
  requirements and business processes; a change nobody stated is a question, not a row.
  A state without `transitions` gets a warning.
- `status`: `draft` or `confirmed`, with `confirmed_by` and `confirmed_on` as the user
  reports them. Never confirm a set yourself.
- `history`: what changed, when and by whom, one entry per change.

`docs/design/codes/source/project.json` holds the document itself:

```json
{
  "title": "Online shop: code definitions",
  "lang": "en",
  "summary": "The closed lists of values the shop uses.",
  "history": [
    { "date": "2026-12-11", "summary": "First version: order status and member status.",
      "source": { "kind": "requirement", "label": "Requirements specification, area Order" },
      "by": "Kim" }
  ]
}
```

`requirements_root`, `decisions_root`, `database_root`, `screens_root` and `api_root` only
when those documents are not under `docs/`. `areas` (`[{ "code": "ORD", "name": "Order" }]`)
only in a project without a requirements specification, which otherwise supplies them. `code_min_length` only when the project must
keep shorter values of a system that already exists (for example `1` for one-character
status columns of a database that is taken over); set it because the user said so, with the
reason in the history, never to get a short code of your own through. `labels` for a language without a file in
`labels/` (take the keys from `labels/en.json`).

### Changing a set later

A code value ends up in stored data, in other systems and in people's heads. So:

- **A value is never deleted and its `code` never changes** once the set was confirmed.
  A value that is no longer given to new data is `retired`: the database and the display
  items keep it, since old data has it; input items and API requests stop offering it.
- **A code is never reused** for another meaning.
- **A `name` may change**; every screen then shows the new word, which is the point.
- **A new value** is added where it belongs in the order. Check `transitions`: how is the
  new state reached and left?
- Add an entry to the set's `history`, and to the history of `project.json` with its
  source. After a change, render this document and every design that points to the set
  (the "used in" list says which), and tell the user which screens, APIs and modules now
  behave differently. A confirmed design that points to a changed set needs to be looked at again
  by its owner: `devdocs.py stale` of `find-dev-docs` lists those places with what is
  different, and keeps listing them until `devdocs.py seen` records that they were looked at.
