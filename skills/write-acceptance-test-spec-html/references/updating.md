# Updating an existing spec

Read this before you change a specification that exists: the page carries its own source and the results saved in it.

## Updating an existing spec

The rendered HTML carries its own source, including any results saved in the browser, so
always start from the file in the folder rather than from an older JSON:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract "docs/test/acceptance/order(ORD)/UAT-ORD.html" -o spec.json
```

Edit the JSON, then render into the same base folder. The Markdown is regenerated, so never
edit the `.md` files by hand.

**Changing the specification** (cases, steps, expected results):

- Set `updated` and `updated_by`, and add what changed to `history`, one short sentence per
  change, naming the case codes. If an entry with today's date and the same author exists,
  append to its `changes`. Never edit or remove earlier entries.
- New cases take the next unused number, wherever in the document they are placed. Never
  renumber existing cases. A removed case's code is retired and not reused.
- When a step or one of its expected results changes, clear the `result`, `executed_on`,
  `executed_by` and `measured` of the checks it affects: a result recorded against the old
  wording no longer says anything.

**Recording a test run**

The customer can record a run without you: in the browser, each expected result has a result
selector, a date field and a name field (and a field for the measured value where a target
is set), and the Save button writes the file (on browsers that cannot write in place, it
downloads a copy to put back in the folder). After that the Markdown is out of date. When
the user says results were saved in the HTML, bring the folder back in step with it:

```bash
python3 <skill-dir>/scripts/render_spec.py --sync "docs/test/acceptance/order(ORD)/UAT-ORD.html"
```

When the user instead tells you the results, set each check's `result` to `OK` or `NG` with
`executed_on` and `executed_by`. Record only what the user reports. Never fill in a result
yourself. Recording results is not a change to the specification: do not touch `updated`,
`updated_by`, or `history`.

**Running the test again (another round)**

A test is run more than once: after a fix, and again before a release to see that nothing
that worked has stopped working. The record of the earlier run is evidence and must not be
overwritten. Before a new run starts:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract "docs/test/acceptance/order(ORD)/UAT-ORD.html" -o spec.json
python3 <skill-dir>/scripts/render_spec.py spec.json --new-round
python3 <skill-dir>/scripts/render_spec.py spec.json --out-dir docs/test/acceptance
```

`--new-round` moves every recorded result, with its date, tester and measured value, into
the `earlier` list of its check and empties the record. The page shows the current run in
the record cells and the earlier runs folded under each expected result. Start a new round
only when the user says a new run begins; a single case repeated after a fix inside the same
run is recorded by changing its result. Never edit or remove an entry of `earlier`.

**Recording the verdict**

When the customer has judged the area, record it in `signoff`, then render and run
`acceptance.py`:

```json
"signoff": { "verdict": "conditional", "by": "Name and role of the person on the customer's side", "on": "2026-12-20",
             "conditions": ["UAT-ORD-02 is run again after the fix, by 2027-01-10."] }
```

- `verdict`: `accepted`, `conditional` (accepted with conditions) or `rejected`.
- `by` and `on` are required: the person on the customer's side who gave it and the date.
- `accepted` is refused while a case is not OK. Accepting with something open is
  `conditional`, with each condition written out.
- Record only a verdict the user reports the customer gave. Never set one yourself, and
  never infer it from the results being all OK.
