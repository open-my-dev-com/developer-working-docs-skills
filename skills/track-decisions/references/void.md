# A number that should not have been an item

Read this when an item turns out never to have been a question for the project.

## A number that should not have been an item

An item that was never a question for the project (a bundle to approve, a matter of one
person, something a requirement already settled) is not withdrawn. Withdrawn says "a fair
question that is no longer needed"; this one was wrong to ask, and while its text stands
in the register someone will read it as a question or, worse, follow its answer. Deleting
the file leaves a hole in the numbers. Make it void:

```bash
python3 <skill-dir>/scripts/render_spec.py docs/decisions --void DEC-031 \
  --about "Which editor each developer uses" \
  --wrong "It differs from person to person, and was asked as one decision for the project." \
  --right "Each person sets it on their own computer. Nothing is recorded in the project." \
  --by "<who said so>"          # --instead DEC-040 DEC-041 when it was asked again the right way
```

- Only on the user's word, and show them the three texts before you run it.
- `--about` is one line **written anew**. Do not copy the old title or question into it,
  and put no name of a person and nothing personal in any of the three. They are all that
  stays.
- The command rewrites the file to the id and these texts, under `source/void/`. The
  title, the question, the options, the recommendation, the progress and any answer are
  taken out, and the pages lose them with the render.
- The number stays taken. A void number is not counted as waiting or settled, is listed
  with the dashed mark "void", and is never a basis: a document that cites it does not
  render until the citation is taken out or replaced, the same as for a rejected decision,
  and `devdocs.py impact DEC-031` lists the documents. Go through that list with the user
  right after, because something may have been written to follow the wrong answer.
- When the command says the file was committed before, tell the user: the old text is
  still in the history of the repository, and taking it out of there is their decision.
