# Step 5: write, render, and mark

Writing the requirement files, rendering, and marking the area.

## 5. Write, render, and mark

Write the requirement files and render with the requirements skill, at the point named in
step 4 and again after each round of answers. Tell the user each time where the HTML is. Then mark each survey
item of the area:

```bash
python3 <skill-dir>/scripts/extract.py mark S-007 --done REQ-MEM-001 REQ-MEM-002
python3 <skill-dir>/scripts/extract.py mark S-001 --excluded --reason "Build configuration only"
python3 <skill-dir>/scripts/extract.py mark S-008 --asked DEC-014
```

- `--done`: everything in the item that could be a requirement has been taken. Name the
  requirements. **The command checks this file by file** and refuses while a file of the
  item is named by no requirement and excluded by nothing; it lists those files. A
  requirement names the files themselves: a folder among its `built.refs` accounts for
  none of the files in it. For each,
  either it belongs to a requirement (add it to that requirement's `built.refs` or name it
  as a source), or you read it and it holds nothing to take:

  ```bash
  python3 <skill-dir>/scripts/extract.py nothing src/member/util/date.ts --reason "Date formatting helper, no behaviour of its own"
  ```

  Do this only for files you have read. The check catches a file that was skipped; it
  cannot catch a behaviour overlooked inside a file that was read, which is why the user
  goes through the list of each area.
- `--excluded`: the item holds nothing the documents could be based on. The reason is
  required, and the path is also written to `not_a_source` in `docs/devdocs.json`, which
  is committed, because that judgment has to outlast the survey.
- `--asked`: the item cannot be finished until a question is answered.

Tell the user what was written, what is open and with whom, and which area you would take
next.
