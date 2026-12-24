# Step 3: the spec JSON, and the codes

The codes of a spec, a scenario and a case, every field of the file, how its texts are written, and the labels. Read it before you write or change a spec.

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
  "code": "UT-RESP",
  "title": "Name of the test",
  "date": "2026-12-07",
  "author": "",
  "updated": "",
  "updated_by": "",
  "history": [
    { "date": "2026-12-07", "author": "", "changes": ["Initial version"] }
  ],
  "summary": "One or two sentences on what is verified.",
  "cases": ["UT-RESP-01", "UT-RESP-02"],
  "conditions": [
    { "title": "Value of x", "children": [
      { "text": "2", "cases": ["UT-RESP-01"] },
      { "text": "3", "cases": ["UT-RESP-02"] }
    ]}
  ],
  "expectations": [
    { "title": "Response body", "children": [
      { "text": "The format is JSON", "cases": ["UT-RESP-01", "UT-RESP-02"] }
    ]}
  ]
}
```

- `lang`: the language code of the document (`en`, `ko`, `ja`, `fr`, `de`, `vi`, ...). Any
  language works. See "Labels" below for the fixed words of the page.
- `date` and `author` record who first wrote the spec and when: today's date in `YYYY-MM-DD`
  and the user's name if you know it. Leave `author` empty when unknown; the script prints
  the "not stated" label. Never change these two when editing.
- `updated` and `updated_by` record the latest revision. Leave both empty in a new spec (the
  script prints "none"). See `updating.md` for when to fill them.
- `history` is the change log, shown as a collapsed section between the header and the table.
  A new spec has one entry with the same date and author as above and a single change such
  as "Initial version", written in the document language.
- `conditions` hold inputs and preconditions. `expectations` hold expected results.
- A node is either a **group** (`title` and `children`) or a **row** (`text` and `cases`).
  Groups nest as deep as the data needs.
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

Rules that keep the table unambiguous:

- **A group is a heading, never a check.** "JSON" as a group only gathers the fields below it.
  If the format itself must be verified, add a separate row such as "The format is JSON".
- **One statement per row**, written as something observable: "The log `response.sent` is output",
  not "logging works". Name the real message, code or value; a placeholder such as "XXX" is
  not something a tester can look for. A long sentence is still one row.
- **Values of one input are sibling rows under a group named after the input**, and each case
  normally marks exactly one of them.
- **Every row is evaluated for every case.** If the log row is blank for a case, the spec is
  saying that the log must not be output there.
