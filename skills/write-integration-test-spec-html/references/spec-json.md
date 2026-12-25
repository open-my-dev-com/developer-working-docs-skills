# Step 3: the spec JSON, and the codes

The codes of a spec, a scenario and a case, every field of the file, how its texts are written, and the labels. Read it before you write or change a spec.

## Contents

- Codes
- 3. Write the spec JSON

## Codes

- **Spec code** `IT-XXXX`: `XXXX` is 1 to 4 uppercase letters or digits naming the flow
  (`IT-ORDR`, `IT-AUTH`). Use the code the user gives; otherwise propose one and mention it
  when you deliver.
- **Case code**: the spec code plus a two digit number, starting at `01`, numbered through
  the whole spec in document order (not restarting in each scenario).

Teams differ on whether the code should also show internal or external, so this is a
setting rather than a fixed rule:

| `code_marker` | Internal | External | Where it is common |
|---|---|---|---|
| `none` (default) | `IT-ORDR` | `IT-ORDR` | The kind is shown in the header only |
| `suffix` | `ITA-ORDR` | `ITB-ORDR` | Japanese projects (ITa / ITb) |
| `prefix` | `CIT-ORDR` | `SIT-ORDR` | ISTQB terms: component / system integration testing |

Decide it once per project, in this order:

1. If `docs/test/integration/` already holds specs, use the style their codes show.
2. If the user has said which they want, use that.
3. Otherwise ask once, before writing the first spec: plain `IT`, a mark after `IT`, or a
   mark before `IT`, showing the examples above. If they have no preference, use `none`.

The marks themselves can be replaced with `code_marks`, for example
`{"internal": "I", "external": "E"}` with `suffix` gives `ITI-ORDR` and `ITE-ORDR`. Each mark
is 1 or 2 uppercase letters or digits. Keep one style for the whole project.

## 3. Write the spec JSON

See `assets/example.json` for a complete file and `assets/example.html` for what it renders to.

```json
{
  "lang": "en",
  "kind": "external",
  "code_marker": "none",
  "code": "IT-ORDR",
  "title": "Order placement with payment gateway",
  "date": "2026-12-07",
  "author": "",
  "updated": "",
  "updated_by": "",
  "history": [
    { "date": "2026-12-07", "author": "", "changes": ["Initial version"] }
  ],
  "summary": "One or two sentences on what is verified.",
  "targets": ["Order API", "Inventory service", "Payment client"],
  "external_systems": ["Payment gateway (sandbox)"],
  "scenarios": [
    { "title": "Place an order",
      "description": "Checks that stock and money move together: both the reservation and the charge happen, or neither does.",
      "verifies": ["SCR-ORD-030"],
      "cases": [
        { "code": "IT-ORDR-01",
          "title": "Payment succeeds",
          "purpose": "The normal path: stock is reserved and the card is charged exactly once.",
          "verifies": ["REQ-ORD-001", "API-ORD-021"],
          "preconditions": ["Product `P-100` has 5 units in stock"],
          "steps": [
            { "action": "Click the cart icon.",
              "checks": [] },
            { "action": "Click [Checkout].",
              "checks": [] },
            { "action": "On the Checkout screen enter:\n[Card number] `4111 1111 1111 1111`\nThen click [Place order].",
              "checks": [
                { "expected": "The Order complete screen appears.",
                  "result": "", "executed_on": "", "executed_by": "" },
                { "expected": "The screen shows an order number.",
                  "result": "", "executed_on": "", "executed_by": "" }
              ] }
          ] }
      ]}
  ]
}
```

- `kind`: `internal` or `external`.
- `code_marker`: `none`, `suffix`, or `prefix` as decided above; optional `code_marks` to
  replace the default marks. The script checks that `code` matches the kind and the style.
- `targets`: the components of the system under test that take part, two or more.
- `external_systems`: the outside systems involved. Required for external, empty for internal.
- `date`, `author`: who first wrote the spec and when. Never change them when editing.
- `updated`, `updated_by`, `history`: the revision record. A new spec leaves the first two
  empty and has one history entry such as "Initial version" in the document language.
- Wrap identifiers and literal values in backticks to set them in monospace.
- `scope`, `environment`, `entry_criteria`, `exit_criteria`: optional lists of sentences shown
  in the head of the document. Use them when the spec has something to say there, for
  example what has to be finished before these cases can be run. Write only what the material
  or the user states.
- A check may carry `target` (a value that must be reached, with its unit and the condition
  it holds under) and `measured` (what the run gave). Use it when the expected result is a
  number, such as a time limit on an interface; the tester enters the measured value next to
  the result.

Rules for scenarios and cases:

- **A scenario's `description` says what the scenario is there to verify**, in one or two
  sentences: the risk or the property, not a restatement of the title. A reader should be
  able to tell from it why these cases exist.
- **A case's `purpose` says what this one run adds**: the situation it puts the flow in and
  what must hold. Optional, but write it whenever the title alone does not make it obvious.
- **`verifies` names what the case is there to show**: the ids of the requirements
  (`REQ-...`), screens (`SCR-...`), APIs (`API-...`), business processes (`BP-...`),
  operation scenarios (`S-...`) and modules of the module design (`MOD-...`) it checks. Where
  there is no screen or API between the parts, name the modules that work together, next to
  the requirement. On a scenario it holds for every case of it; a case adds its own. In a
  project that keeps these documents under
  `docs/`, every case names at least one requirement, the renderer refuses an id that does
  not exist or was retired, and the document shows each as its name with the id behind it.
  Take the ids from the documents the case was written from; do not attach a requirement
  because its title sounds close. A case you cannot tie to a requirement is either checking
  something nobody asked for or points at a requirement that is missing: tell the user.
  This is what lets `find-dev-docs` say which cases to look at again when a requirement
  changes (`devdocs.py impact REQ-...`) and which requirements no case names
  (`devdocs.py untested`).

- **Preconditions state what must be true before step 1**, concretely enough to set up and
  to check: which account is logged in, what a named screen shows, what data exists.
  `Product P-100 shows In stock: 5 on the admin Inventory screen`, not "stock exists".
  What holds for every case of a scenario goes once into the scenario's own `preconditions`;
  each case then shows it in front of its own, so a case can still be run alone.
- **A step is one action; its `checks` are everything to verify after that action.** Each
  check is one observation with its own result, so that when one of three things is wrong
  the record shows which. Do not fold several observations into one `expected` sentence, and
  do not invent steps like "look at the same screen" just to hold another check.
- A step that only prepares the next one has an empty `checks` list, but every case needs at
  least one check.

### Writing steps a tester can follow

The person running the test may never have seen the code. Write each step so that they can
do it without asking anyone.

- **Go through the screen whenever there is one.** If the flow has a user interface, the
  tester acts on the screen and checks the result on a screen: the page that appears, a
  message, a value in a list, another screen that shows the stored state (an order history,
  an admin page). This is how the integration is really used, and it needs no special tools.
- **Use something else only for what no screen shows**: a log line, a row in a table, a
  message on a queue, a call to an API that has no screen in front of it. Then give the exact
  command, query, or request to run and what to look for in its output, and say in the step
  that no screen shows it.
- **Name the screen and how to reach it**: the menu path or the URL, the first time a screen
  appears in a case.
- **Name every field with the value to enter and every button to click**, using the labels
  exactly as the screen shows them, in square brackets: enter `2` in [Quantity] and click
  [Add to cart]. Give real values, never "a valid card number".
- **One action per step.** Filling in one form and submitting it is one step; list the
  fields on separate lines (use a line break in the text) so they are easy to follow.
- **State each expected result as what appears where**: the screen that opens, the exact
  message text, the field and the value it shows. When the result has to be looked up
  somewhere else (another screen, a mailbox, a log), make that lookup its own step.

Take screen names, field labels, button labels, and message texts from the UI code, the
screen design, or the user. Do not invent them: a tester looking for a button that is
labelled differently will stop. If you cannot find a label, ask.
- Leave each check's `result`, `executed_on`, and `executed_by` empty when writing a spec.
  They are filled in when the test is run.
- Write every title, description, purpose, precondition, step, and expected result in the
  document language. Only identifiers and literal values stay as they are in the source.

### Labels

The fixed words of the page come from `labels/<lang>.json`. If a file exists for the language
(list the folder; a regional code such as `pt-BR` falls back to `pt`), setting `lang` is all
that is needed. For any other language, read `labels/en.json` and add a `labels` object to
the spec JSON that translates every key; the script refuses to render while one is missing.
`labels` in the spec also overrides single keys when the user prefers different wording.
