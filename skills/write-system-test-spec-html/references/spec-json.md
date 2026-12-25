# Step 3: the spec JSON, and the codes

The codes of a spec, a scenario and a case, every field of the file, how its texts are written, and the labels. Read it before you write or change a spec.

## Contents

- Codes
- 3. Write the spec JSON

## Codes

- **Spec code** `ST-XXXX`: `XXXX` is 1 to 4 uppercase letters or digits naming the business
  area or the flow (`ST-ORD`). Use the code the user gives; otherwise propose one.
- **Case code**: the spec code plus a two digit number from `01`, through the whole spec.

## 3. Write the spec JSON

See `assets/example.json` for a complete file and `assets/example.html` for what it renders to.

```json
{
  "lang": "en",
  "code": "ST-ORD",
  "title": "Order handling from order entry to shipment",
  "date": "2026-12-11",
  "author": "",
  "updated": "",
  "updated_by": "",
  "history": [ { "date": "2026-12-11", "author": "", "changes": ["Initial version"] } ],
  "summary": "One or two sentences on what is verified.",
  "scope": ["What is tested.", "Not included: what another specification covers, by name."],
  "environment": ["Which environment.", "What data, in what volume."],
  "entry_criteria": ["What has to be finished before this test starts."],
  "exit_criteria": ["What has to hold for this test to count as finished."],
  "scenarios": [
    { "title": "Response time",
      "description": "Checks the response time the requirements state, at the data volume of the first year.",
      "verifies": ["REQ-ORD-010"],
      "cases": [
        { "code": "ST-ORD-02",
          "title": "Order list with 50,000 orders",
          "purpose": "The screen used most often stays within the agreed time at full volume.",
          "preconditions": ["50,000 orders are loaded"],
          "steps": [
            { "action": "Run `k6 run --vus 20 --duration 5m order-list.js` and read `p(95)`.",
              "checks": [
                { "expected": "The 95th percentile of the response time is within the target.",
                  "target": "`p(95)` 2 seconds or less with 20 users at once",
                  "measured": "",
                  "result": "", "executed_on": "", "executed_by": "" }
              ] }
          ] }
      ]}
  ]
}
```

- `scope`, `environment` and `exit_criteria` are required, `entry_criteria` is expected.
  They replace a separate test plan: a reader learns from the head of the document what this
  test covers, where it runs, when it may start and when it is done. In `scope`, name what
  is left to the integration and acceptance specifications so that nothing is assumed to be
  covered twice or not at all. Take entry and exit conditions from the user or the project
  plan; propose them when nobody has stated them, and say that they are your proposal.
- `verifies` on a scenario or a case names what it shows: business processes (`BP-...`),
  requirements (`REQ-...`), operation scenarios (`S-...`), screens (`SCR-...`), APIs
  (`API-...`) and modules of the module design (`MOD-...`). The renderer
  refuses an id that does not exist or was retired and shows each as its name with the id
  behind it. Every case names at least one requirement or sits in a scenario that does.
- A check with a number to reach carries `target`: the value, its unit and the condition it
  holds under, as the requirement states it. `measured` stays empty until the test is run.
  A check without a number has neither.
- `date`, `author`: who first wrote the spec and when. Never change them when editing.
- Leave `result`, `executed_on`, `executed_by` and `measured` empty when writing a spec.
- Wrap identifiers and literal values in backticks.

Rules for scenarios and cases:

- A scenario's `description` says what it is there to verify, not a restatement of the title.
- Preconditions state what must be true before step 1, concretely enough to set up and to
  check. What holds for every case of a scenario goes into the scenario's `preconditions`.
- A step is one action; its `checks` are everything to verify after it, one observation
  each. Every case needs at least one check.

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
