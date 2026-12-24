# Step 3: the spec JSON, and the codes

The codes of a spec, a scenario and a case, every field of the file, how its texts are written, and the labels. Read it before you write or change a spec.

## Codes

- **Spec code** `UAT-<AREA>`: the code of the requirement area (`UAT-ORD` for the area
  `order(ORD)`). One specification per area. The renderer refuses a code that is not an area.
- **Case code**: the spec code plus a two digit number from `01`, through the whole spec.

## 3. Write the spec JSON

See `assets/example.json` for a complete file and `assets/example.html` for what it renders to.

```json
{
  "lang": "en",
  "code": "UAT-ORD",
  "title": "Order handling",
  "date": "2026-12-11",
  "author": "",
  "updated": "",
  "updated_by": "",
  "history": [ { "date": "2026-12-11", "author": "", "changes": ["Initial version"] } ],
  "summary": "Who judges what in this area.",
  "scope": ["The requirements of the area Order handling.", "Not included: the other areas."],
  "environment": ["Which environment, with what data.", "Whose accounts."],
  "entry_criteria": ["What has to be finished before the customer starts."],
  "exit_criteria": ["What has to hold for the acceptance of this area to be complete."],
  "signoff": { "verdict": "", "by": "", "on": "", "conditions": [] },
  "scenarios": [
    { "title": "Taking an order by telephone",
      "description": "A clerk takes an order while the customer is on the line.",
      "preconditions": ["You are logged in with your own account"],
      "cases": [
        { "code": "UAT-ORD-01",
          "title": "An order for goods in stock",
          "purpose": "The everyday case: the order is saved and the stock goes down.",
          "covers": [ { "requirement": "REQ-ORD-001", "criteria": [1, 2] } ],
          "steps": [
            { "action": "Open [Orders] > [New order], enter an order for 2 pieces of `P-100` and click [Save].",
              "checks": [
                { "expected": "The order is saved and shows the status `Received`.",
                  "result": "", "executed_on": "", "executed_by": "" }
              ] }
          ] }
      ]}
  ]
}
```

- `covers` is required on every case: the requirement and the numbers of its acceptance
  criteria the case shows, counted from 1 in the order the requirement lists them. The
  renderer refuses a requirement that does not exist or was retired and a number the
  requirement does not have, and prints the text of each criterion in the case so the
  customer reads what they are judging.
- `scope`, `environment` and `exit_criteria` are required, `entry_criteria` is expected.
  They replace a separate test plan. Take them from the user or the contract; when you
  propose them, say so. What counts as accepted is the customer's to decide.
- `signoff` stays empty until the customer has judged the area (see below).
- `date`, `author`: who first wrote the spec and when. Never change them when editing.
- Leave `result`, `executed_on` and `executed_by` empty when writing a spec.
- Screen labels go in square brackets exactly as shown, literal values in backticks.

Rules for scenarios and cases:

- A scenario's `description` says what piece of work it is, in the customer's words.
- Preconditions state what must be true before step 1. What holds for every case of a
  scenario goes into the scenario's `preconditions`.
- A step is one thing the customer does; its `checks` are what they should then see, one
  observation each. State each expected result as what appears where. Every case needs at
  least one check.
- Keep steps at the level of the work. "Enter an order for 2 pieces of `P-100`" is enough
  for someone who was shown the screens; field by field instructions belong to the
  integration test.

### Labels

The fixed words of the page come from `labels/<lang>.json`. If a file exists for the language
(list the folder; a regional code such as `pt-BR` falls back to `pt`), setting `lang` is all
that is needed. For any other language, read `labels/en.json` and add a `labels` object to
the spec JSON that translates every key; the script refuses to render while one is missing.
`labels` in the spec also overrides single keys when the user prefers different wording.
