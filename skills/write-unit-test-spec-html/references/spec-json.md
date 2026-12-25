# Step 3: the spec JSON, and the codes

The codes of a spec, a scenario and a case, every field of the file, how its texts are written, and the labels. Read it before you write or change a spec.

## Contents

- Codes
- Write the spec JSON: the file and each of its fields
- Labels
- How the table is written: data as structure, together or one of, statements
- The words

## Codes

Every specification has a spec code, and every case code is built from it:

- **Spec code** `UT-XXXX`: `XXXX` is 1 to 4 uppercase letters or digits naming the unit under
  test (`UT-RESP`, `UT-AUTH`, `UT-CALC`). Use the code the user gives; otherwise propose one
  and mention it when you deliver. If the project already has specs, pick a code that does
  not collide with theirs.
- **Case code** `UT-XXXX-01`: the spec code plus a two digit number, starting at `01`, in the
  order the columns appear.

## 3. Write the spec JSON

See `assets/example.json` for a complete file and `assets/example.html` for what it renders to.

```json
{
  "lang": "en",
  "code": "UT-ORDT",
  "title": "Amount to pay for an order",
  "date": "2026-12-07",
  "author": "",
  "updated": "",
  "updated_by": "",
  "history": [
    { "date": "2026-12-07", "author": "", "changes": ["Initial version"] }
  ],
  "target": [
    { "name": "Module", "value": "MOD-ORD-002 Order amount" },
    { "name": "Operation", "value": "`calculateTotal(order)`" }
  ],
  "modules": [
    { "id": "MOD-ORD-002", "operations": ["calculateTotal"] }
  ],
  "purpose": ["The discount follows the kind of coupon: a fixed amount or a percentage."],
  "setup": ["The items of the order (unit price and quantity of each)", "The coupon"],
  "cases": [
    { "code": "UT-ORDT-01", "title": "An order without a coupon" },
    { "code": "UT-ORDT-02", "title": "A coupon of a fixed amount" }
  ],
  "conditions": [
    { "title": "Order", "children": [
      { "title": "Items", "children": [
        { "title": "[0] Notebook", "children": [
          { "text": "Unit price", "value": "5,000", "cases": ["UT-ORDT-01", "UT-ORDT-02"] },
          { "text": "Quantity", "value": "3", "cases": ["UT-ORDT-01", "UT-ORDT-02"] }
        ]}
      ]},
      { "title": "Coupon", "children": [
        { "title": "Kind", "choice": true, "children": [
          { "text": "None", "cases": ["UT-ORDT-01"] },
          { "text": "Fixed amount", "cases": ["UT-ORDT-02"] }
        ]},
        { "text": "Amount", "value": "5,000", "cases": ["UT-ORDT-02"] }
      ]}
    ]}
  ],
  "expectations": [
    { "title": "Returned value", "children": [
      { "title": "Amount to pay", "choice": true, "children": [
        { "text": "18,000", "cases": ["UT-ORDT-01"] },
        { "text": "13,000", "cases": ["UT-ORDT-02"] }
      ]}
    ]}
  ]
}
```

- `lang`: the language code of the document (`en`, `ko`, `ja`, `fr`, `de`, `vi`, ...). Any
  language works. See "Labels" below for the fixed words of the page.
- `title`: what is verified and how it behaves, in the words of the people who use it
  ("Amount to pay for an order"). It is not the name of the function turned into a phrase,
  and it carries no module number and no function name: those are in `target`.
- `target`: what is under test, each part with its own name: the module or the class with
  its id when the project has one, and the function, the operation or the query. The names
  are yours, in the language of the document.
- `modules`: the modules of the module design this specification tests, each with its `id`
  and, under `operations`, the physical names (`key`) of the operations it tests, as the
  module design has them. Leave `operations` out when the whole module is tested. Write it
  whenever the unit is a module of the module design, beside `target`: `target` is words and
  is compared with nothing, so a module named only there counts as tested by nothing. Leave
  `modules` out when the project has no module design or the unit is not one of its modules.
  Inside a project with a module design the script refuses an id that is not a module
  there, a module that was retired and an operation the module does not have, so a wrong
  name is found at the render and not by a reader. The header shows each module by its name
  with its id, and the page of the module lists this specification. Outside a project
  nothing is checked and the id is shown as written.
- `date` and `author` record who first wrote the spec and when: today's date in `YYYY-MM-DD`
  and the user's name if you know it. Leave `author` empty when unknown; the script prints
  the "not stated" label. Never change these two when editing.
- `updated` and `updated_by` record the latest revision. Leave both empty in a new spec (the
  script prints "none"). See `updating.md` for when to fill them.
- `history` is the change log, shown as a collapsed section between the header and the table.
  A new spec has one entry with the same date and author as above and a single change such
  as "Initial version", written in the document language.
- `purpose`: what this specification verifies, one point an entry. A reader who reads only
  this list knows which rules of the unit are tested.
- `setup`: what is set up for the test, by name: the data and the conditions the cases
  differ in. No values here; the values are in the table.
- `cases`: each case with its `code` and a `title` that says in a few words what the case
  is there for ("An item with quantity 0"). The title is what tells one column from the
  next, so two cases do not share one.
- `conditions` hold inputs and preconditions. `expectations` hold expected results.
- A node is either a **group** (`title` and `children`) or a **row** (`text` and `cases`).
  Groups nest as deep as the data needs.
- A row with `value` is one attribute: `text` is its name and `value` its value, shown side
  by side. A row without `value` is a statement.
- `"choice": true` on a group says that its rows are alternatives of which a case takes one
  (the kind of the coupon, the value of one input). A group without it holds things that
  are there together: the attributes of an object, the items of a list.
- `cases` on a row lists the case codes for which the row is true. Use `[]` only when the row
  is deliberately true for no case.
- Wrap identifiers and literal values in backticks to set them in monospace.

### Labels

The fixed words of the page (headings, column names, legend) come from a label set, so that
nothing on the page is left in a different language from the content. Label sets live in
`labels/`, one file per language code (`labels/en.json`, `labels/ko.json`, `labels/ja.json`,
and so on; list the folder to see what is available).

- If `labels/<lang>.json` exists, setting `lang` is all that is needed. A regional code falls
  back to its base language (`pt-BR` uses `labels/pt.json`); Traditional Chinese is `zh-TW`.
- For any other language, read `labels/en.json` and add a `labels` object to the spec JSON
  that translates every key in it, using the terms a test engineer writing in that language
  would use. The script refuses to render while a key is missing.
- `labels` in the spec also overrides single keys of an existing language when the user
  prefers different wording.

If the user wants a language or wording kept for future specs, tell them it can be made
permanent by adding or editing a file in `labels/` in the skill.

## How the table is written

Data is written as structure, and behaviour as sentences. That one line decides most of what
follows.

- **Data follows its own shape.** An object is a group, and each of its attributes a row
  with `text` (the name) and `value`. A list is a group, and each of its items a group named
  by what the item is and where it stands (`[0] Notebook`). Go down as many levels as the
  data has. Never put an object, a list or several values into the text of one row: a
  reader cannot find one value in a sentence that holds nine, and a case that differs in one
  value would have to repeat the whole sentence.
- **Each value can be marked by itself.** One row holds one value or one statement. When two
  cases differ in the quantity of one item, the quantity has two rows and everything else
  about the item stays as it is.
- **What several cases share is written once.** An item that is in five cases is one group
  whose rows are marked for the five. A case that adds an item adds a group for that item,
  marked for that case alone. Nothing is copied from one row into another.
- **Together or one of.** Rows that hold together (the attributes of an object) stand in a
  plain group. Rows of which a case takes one (the kind of the coupon; 2 or 3 as the value of
  x) stand in a group with `"choice": true`, and the page says so beside its title. Do not
  add a row such as "not placed" or "none" to a plain group only so that every case marks
  something: that a thing is absent is said by its rows being blank. Do not wrap a single
  row in a group of its own.
- **A group is a heading, never a check.** "JSON" as a group only gathers the fields below it.
  If the format itself must be verified, add a separate row such as "The format is JSON".
- **A statement is one sentence about something observable**: "The log `response.sent` is
  output", not "logging works". Name the real message, code or value; a placeholder such as
  "XXX" is not something a tester can look for. Two sentences are two rows.
- **Expected results follow the same rules.** A returned object is a group with a row or a
  choice for each field; what happens (an error is raised, a log is written, nothing is
  returned) is a sentence.
- **Every row is evaluated for every case.** If the log row is blank for a case, the spec is
  saying that the log must not be output there.
- **A name is not repeated below itself.** Under `[0] Notebook` the row is "Unit price", not
  "Notebook unit price".

## The words

Write the way a developer of that language writes at work. Use the technical term the team
uses, in the form they use it (a loan word stays a loan word; an identifier stays as it is in
the code). Do not replace a term with a description of it, and do not stretch a value into a
sentence: "Quantity | 3", not "the quantity is set to 3".
