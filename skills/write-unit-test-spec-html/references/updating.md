# Updating an existing spec

Read this before you change a specification that exists: the page carries its own source and the results saved in it.

## Updating an existing spec

The rendered HTML carries its own source, so edits never start from scratch:

```bash
python3 <skill-dir>/scripts/render_spec.py --extract docs/test/unit/UT-RESP/UT-RESP.html -o spec.json
```

Edit the JSON, then record the revision before rendering again:

- Set `updated` to today's date and `updated_by` to the person making the change (empty if
  unknown). Leave `date`, `author`, and `code` as they are.
- Add what changed to `history`, one short sentence per change, naming the case codes or rows
  affected ("Added UT-RESP-03 for x = 0"). The history is grouped by date and author: if an
  entry with today's date and the same author already exists, append to its `changes` instead
  of starting a new entry. Never edit or remove earlier entries.

Other people refer to cases by code in reviews, test code,
and bug reports, so codes must stay stable:

- New cases go at the right end with the next unused number. The table grows to the right.
- Never renumber or reorder existing cases.
- When a case is removed, its code is retired and not reused.
- When adding a row, decide its mark for every existing case, not only for the new ones.

Render into the same base folder as before. The Markdown is regenerated from the JSON, so
never edit the `.md` files by hand; a change made there is overwritten on the next render.
The file of a removed case is deleted from `md-case/` automatically. If the folder has no
Markdown because the user opted out earlier, keep using `--no-md`.

If `--extract` reports no embedded source (a file not made by this skill), rebuild the JSON by
reading the table, and confirm the result with the user before changing anything.

## A spec written in the earlier form

A spec from before has its cases as plain codes, a `summary` in place of `purpose`, and may
hold a whole list of objects in the text of one row. It still renders, with warnings. When
you change such a spec for another reason, bring it to the present form in the same change,
and say so in the history: give each case a title, write `target`, `purpose` and `setup`,
and take every row that holds several values apart into groups and attribute rows
(`spec-json.md`, "How the table is written"). The marks do not change: each new row is
marked for the cases the old row was marked for. Rows added before only to satisfy a
warning ("not placed", a group around a single row) go.

A spec that names its module only in `target` renders with a warning that says what to
write. Give it `modules` (`spec-json.md`) in the same change: until then the module design
does not list the specification and `devdocs.py untested` lists the module as tested by
nothing. Take the names of the operations from the module design, not from the code.

## The module design changed

When an operation was renamed or removed, or a module was retired, the next render of a
spec that names it under `modules` stops with an error. Correct the name, or take out what
is no longer there together with the cases that tested it, and say so in the history.
