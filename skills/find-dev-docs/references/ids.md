# Ids: links in a page, and a kind whose numbers run out

Read this when the user asks about the links of ids in the pages, or when a skill says that the ids of a kind are full.

## Ids in a page are links

After each render the index turns every id of another item in the pages of the documents
into a link to the place of that id (a page you keep elsewhere under `docs/` and the
meetings are left alone): a requirement named as the basis of a module leads to
the requirement, with its reason, where it came from and its history, and from there to the
decision it rests on. Nothing has to be written for it, and a page opened as a file works
the same as one served. An id is linked only when its place exists (the page of that item,
or the item in the page of its document), so an id of a document that is not written yet
stays text. The Markdown copies are not linked.

When a user asks where a requirement or a decision came from, the same path answers it:
`devdocs.py impact <id>` for what names it, and the item itself for its sources.

## When the numbers of a kind of id run out

An id ends in a number with leading zeros (`REQ-ORD-001`, `DEC-014`), and the ids of one
kind have one width. There is no largest number. When the next id no longer fits (after
999 with three digits), the skill that gives out ids stops and names this command instead
of handing out `1000` next to `999`:

```bash
python3 <skill-dir>/scripts/ids.py check              # the width of each kind, and what is due
python3 <skill-dir>/scripts/ids.py widen REQ          # what would change; nothing is written
python3 <skill-dir>/scripts/ids.py widen REQ --write  # every REQ id gets one more digit: 001 becomes 0001
```

1. Tell the user that the kind is full and what widening does. Run it without `--write` and
   show them the list: the files renamed, the places rewritten, and the files outside the
   documents (code, tests) that name an id in the old width.
2. With their word, run it with `--write`. Every `.json`, `.md` and `.html` under `docs/`
   is rewritten, the rules file and the plans too; a copy of each file as it was is kept
   under `.ai/tmp/ids/`. `docs/local/` and `docs/meetings/` are left as they are: they
   record what was said at the time.
3. Files outside the documents are never changed by the command. Ask the user whether the
   ids in the code are to be changed as well, and change them only on their word.
4. Render the documents again with their skills, then ask for the id again: the count goes
   on at `1000`. The commit is the user's.

Commit messages and tickets keep the old form. `devdocs.py impact REQ-ORD-001` still finds
the requirement and says how it is written now. An id is never made shorter. A kind the
check reports with two widths is brought to the wider one with the command it names.
