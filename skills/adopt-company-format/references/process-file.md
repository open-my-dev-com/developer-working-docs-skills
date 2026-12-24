# Step 5: write the process

What `docs/formats/<id>/process.md` holds and how it is written.

## 5. Write the process

Fill `docs/formats/<id>/process.md`. It is written for an AI in a later session that has
never seen this conversation and must be able to write the file from it without looking at
the template's meaning again. Each section keeps its marker line; the headings follow the
language of the project.

| Section | What it holds |
|---|---|
| Head | Customer, kind of document, the template folder, the state (`draft`, `trial`, `agreed`), who agreed and when |
| Overview | The file: type, which template it is a copy of, the unit of a file (one per screen, one for all), the file name rule, where it is kept, and which source file the fields below belong to |
| How the file is written | The tool, what was checked in step 3, and the rules that hold everywhere: line breaks inside a cell, dates, wording, what may and may not be changed in the template |
| **What is written where** | **The bulk.** One table per sheet or chapter: place, name of the box, what is written, source field, form. For a repeating table: header row, first data row, prepared rows, every column, the order of the rows, and what to do when the rows run out. For pictures: the range, which file, how it is fitted |
| What the template asks and the project does not record | The decisions of list 2, by place |
| What the project records and the template has no place for | The decisions of list 3 |
| What is filled in after the hand-over | For each kind (results, verdict, approval): where it is recorded first, and how and when it reaches the other document |
| Writing order | The steps in order, from the source being ready to the file being complete |
| Check after writing | What to compare in the file against the source: counts of rows, numbers matching the picture, references that must resolve, places that must stay empty or untouched |
| When the source changes | Which places are written again and how the revision history of the file is kept |
| Open points | What still waits, each with its id in the decision register |
| History | Changes to this process |

Write "What is written where" so that it decides every cell. "Describe the item" decides
nothing. "Column J: one per line: the rules, then `Choices: ...`, then `Check: rule
(when)`; empty when there is none" does.

Check the file:

```bash
python3 <skill-dir>/scripts/formats.py check docs/formats/<id>
python3 <skill-dir>/scripts/formats.py list           # every format and what it applies to
```
