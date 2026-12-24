# Updating an existing spec

Read this before you change a specification that exists: the page carries its own source and the results saved in it.

## Updating an existing spec

The rendered HTML carries its own source, including any results saved in the browser, so
always start from the file in the folder rather than from an older JSON:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract docs/test/integration/IT-ORDR/IT-ORDR.html -o spec.json
```

Edit the JSON, then render into the same base folder. The Markdown is regenerated, so never
edit the `.md` files by hand. If the folder has no Markdown because the user opted out
earlier, keep using `--no-md`.

**Changing the specification** (cases, steps, expected results):

- Set `updated` and `updated_by`, and add what changed to `history`, one short sentence per
  change, naming the case codes. The history is grouped by date and author: if an entry with
  today's date and the same author exists, append to its `changes`. Never edit or remove
  earlier entries.
- New cases take the next unused number, wherever in the document they are placed. Never
  renumber existing cases. A removed case's code is retired and not reused.
- When a step or one of its expected results changes, clear the `result`, `executed_on`, and
  `executed_by` of the checks it affects: a result recorded against the old wording no
  longer says anything.

**Recording a test run**

The tester can record a run without you: in the browser, each expected result has a result
selector, a date field, and a name field, and the Save button writes the file
(on browsers that cannot write in place, it downloads a copy to put back in the folder).
After that the Markdown is out of date. When the user says they saved results in the HTML,
bring the folder back in step with it:

```bash
python3 <skill-dir>/scripts/render_spec.py --sync docs/test/integration/IT-ORDR/IT-ORDR.html
```

When the user instead tells you the results:

- Set each check's `result` to `OK` or `NG`, with `executed_on` and `executed_by`. A case
  shows OK when every check is OK, NG when any check is NG, and not run otherwise. The
  overview shows the latest run date and everyone who recorded a check.
- Record only what the user reports. Never fill in a result yourself.

Either way, recording results is not a change to the specification: do not touch `updated`,
`updated_by`, or `history`.

**Running the test again (another round)**

A test is run more than once: after a fix, and again before a release to see that nothing
that worked has stopped working. The record of the earlier run is evidence and must not be
overwritten. Before a new run starts:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract docs/test/integration/IT-ORDR/IT-ORDR.html -o spec.json
python3 <skill-dir>/scripts/render_spec.py spec.json --new-round
python3 <skill-dir>/scripts/render_spec.py spec.json --out-dir docs/test/integration
```

`--new-round` moves every recorded result, with its date, tester and measured value, into
the `earlier` list of its check and empties the record. The page shows the current run in
the record cells and the earlier runs folded under each expected result. Start a new round
only when the user says a new run begins; a single case repeated after a fix inside the same
run is recorded by changing its result. Never edit or remove an entry of `earlier`.
