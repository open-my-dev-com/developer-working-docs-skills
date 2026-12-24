# Answers given on the page

Read this when the user wants to answer on the decisions page, or says they have answered there.

## Answers given on the page

The user can answer waiting items on the decisions page itself, instead of telling you in
the chat. A page opened as a file cannot write anything, so a small server on the user's
own computer takes the answers:

```bash
python3 <skill-dir>/scripts/answer_server.py start      # prints the address to open; stops by itself when not used
```

An item answered on the page is marked "answered, not applied yet" wherever the page lists
it, and the page counts how many were answered; it stays under Waiting until you apply it.

Start it when the user wants to answer on the page (in the background, if your tool can),
and give them the address it prints. They can also run the line themselves in a terminal.
Opened through that address, every waiting item shows its options to pick from, one more
choice for an answer of the user's own ("none of these"), and a field in which that answer
or a remark is written. Saving changes nothing in the register: the answers are kept
in `.ai/tmp/answers/answers.json`, which is never committed, until you apply them. The
session start tells you when answers wait there.

When the user says they have answered ("I answered the decisions on the page, apply them"):

```bash
python3 <skill-dir>/scripts/answer_server.py list
```

For each answer:

1. Read it against the item. **The user has answered. Do not ask them the same thing a
   second time.** An answer is applied; it is not put back to them for confirmation ("do
   you mean ...?"). What kind of answer it is decides what you do:

   | The answer | What you do |
   |---|---|
   | An option, with or without a remark | The option is the `option`; the remark goes into `decided` in the user's words. A remark that narrows or adds to the option is part of the decision. |
   | An answer of the user's own, no option picked | `decided` is what they wrote; `option` is left out. Work out what follows for the documents and write it. |
   | **A condition** ("B if such errors really happen, otherwise A") | The user gave you the rule; finding the fact is your work. Look it up (the code, the logs, the documents), decide by their rule, and record in `decided` the fact you found and the option it leads to. |
   | **A question back** ("which fee is meant?", "when else does this happen?") | Answer it yourself: look it up, correct the item (the wording, the `context`), and go on. If their answer, once that is known, settles the item, settle it. |

   After applying, tell the user in one message what you understood and what you did with
   each answer ("DEC-012: support cancelled eleven shipped orders last month, so it does
   happen; B by your rule"). They correct you if it is wrong; that is cheaper for
   them than answering twice.

   An item goes back to the user only in two cases, and then it stays waiting **in the
   register**, with what you found added to its `context` and the one open point as its
   question, so that they answer on the page once more and not in a chat thread:
   - the answer contradicts a settled decision, and both cannot hold;
   - the fact the answer depends on cannot be found by any means you have (how often it
     happens in production, what the customer's contract says). Say what you looked at.

   A detail the answer leaves open and that has a reasonable default is not a reason to
   ask: take the default, say so in `decided`.
2. Apply it as any other answer (the steps above): `status`, `outcome` with `by` the person
   who answered, `on` the date of the answer, and `source` `{ "kind": "document", "label":
   "Answered on the decisions page", "ref": "docs/decisions/decisions.html" }`; then the
   requirements, `reflected_in`, and the designs that pointed to the item.
3. An answer to an item that was settled meanwhile is shown by `list` as such: tell the user,
   do not overwrite the outcome.
4. Render, then remove what was applied: `answer_server.py clear DEC-004 DEC-006`.
5. Tell the user what was recorded and which documents changed, how you read each answer
   that was a condition or a question back, and which items went back to waiting and why.

The server listens on the user's own computer only, takes a write only from a page it
served itself, and accepts nothing but an answer to a waiting item. It serves `docs/`
without `docs/local/`. Do not start it on another address or leave it running on purpose.

When someone answers only part of it, or says when they will answer, do not settle the
item; add a line to `progress`:

```json
"progress": [ { "date": "2026-12-08", "note": "They will answer after the standards meeting on 12-15." } ]
```

An item that is no longer needed (the answer was found in a document, the feature was
dropped) becomes `withdrawn` with `withdrawn_reason` and `withdrawn_on`. Do not delete items, and never reuse
an id.
