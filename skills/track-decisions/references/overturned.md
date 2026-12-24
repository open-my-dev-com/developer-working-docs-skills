# When a decision is overturned later

Read this when something that was decided is now decided differently.

## When a decision is overturned later

What was decided once and is decided differently now must not go on being cited as if it
applied. Do not edit the earlier item: it stays the record of what was decided then.

1. Add a new item for the matter as it stands now, with `"supersedes": ["DEC-011"]`, and
   settle it as any item (status, `outcome` with who said it, when and where).
2. Render the register. The earlier item is shown as replaced, with the id of the item
   that replaced it; its file is not changed.
3. Find everything that names the earlier item, when `find-dev-docs` is available:

   ```bash
   python3 <find-dev-docs skill dir>/scripts/devdocs.py impact DEC-011
   ```

4. Go through that list with the user. Each place either follows the new decision (change
   it and cite the new item or the requirement) or no longer needs the citation. A
   requirement the earlier decision led to is changed through
   `write-requirements-spec-html`, with a history line naming the new item; the designs
   that follow that requirement are then found with `devdocs.py impact REQ-...`, taken
   back to draft and confirmed again.
5. History lines that name the earlier item stay as they are.

Until step 4 is done, the renderer of every document that still names the earlier item
outside a history refuses to render, and says which file names it. The same holds for an
item that was `rejected` or `withdrawn`: it is not a basis for anything.

`supersedes` names items that were settled. An item that is still waiting is not
superseded but withdrawn, with the reason. When the item to be replaced was itself
replaced already, supersede the one that holds now. `related` is for items that merely
belong together.
