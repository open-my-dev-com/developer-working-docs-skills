# Steps 1 and 2: what the area is for, and reading the code

Where the business requirements of an area come from, and where in the code behaviour is decided. Read it when you start an area.

## 1. What the area is for: the business requirements

**From documents.** Read what was written about the area before or beside the code: issues
and planning notes, the product description, sales and proposal material, manuals for the
people who operate it, documents kept in the history of version control when the project's
own were removed. They say what was intended, which code cannot. Treat them as the
requirements skill treats any material: a source of kind `document`, with the path as its
`ref`. Note how old each is; a specification written before the build may have been
overtaken. Sales and product material counts: what the product promises a customer is a
business requirement.

**From the user.** Then ask, before reading any code, as one short round sized by the rules
of step 4:

- who works with this area, and what work they do with it (their day, not the screens),
- what it is for: what was hard, slow or impossible without it, what it replaces,
- which rules of the business it has to keep whatever the software looks like (an order
  number is never reused; an order paid by invoice is reported separately),
- how they would tell that it does its job.

If the user cannot say, ask who can and register the question; do not fill the gap from the
code.

**Write them down as candidates of category `business`**: the goal or rule, the actor, and
the reason, each with its document or interview source. A handful for an area is normal;
thirty is a sign that functions have crept in. They are shown to the user first in step 4.

## 2. Read the code for behaviour

Look where behaviour that someone could observe is decided, and skip the plumbing:

| Look at | It tells you |
|---|---|
| Routes, controllers, handlers, commands, screens and their forms | What each kind of user can do |
| Validation and checks | The rules: required, limits, formats, allowed values |
| States and the code that changes them | What may happen when, and what may not |
| Permission and role checks | Who may do it |
| Scheduled jobs and event handlers | What the system does on its own, and when |
| Calls to other systems | The interfaces and what is exchanged |
| Messages shown to the user and error cases | What happens when it goes wrong |
| Tests | Behaviour somebody cared enough about to pin down |
| The schema and its constraints | What must always be true of the data |

Read the files; do not infer behaviour from file names.

```bash
python3 <skill-dir>/scripts/extract.py files S-007
```

lists the files of an item with the one-line descriptions from the survey, and shows which
are not accounted for yet. Read every one of them. The descriptions tell you where to
start; they are not a substitute for reading.

**Keep each item in a context of its own.** An area with several items is more than one
agent reads attentively. When the tool has subagents, ask for one per item ("one subagent
per survey item, four at a time"), each told to read the item's files in full and write what
it found to `.ai/tmp/survey/work/<item id>.candidates.md`: every behaviour with the file
and place it was read from, and everything whose intent is unclear. Write the requirements
yourself, from those files, so that duplicates across items are merged in one place. A
candidates file is removed by `extract.py mark` when its item is marked done or excluded:
mark an item as soon as its requirements are written, and its notes go with it. A script
or a draft of your own that you made on the way goes into the same folder and is removed
by you once its result is in the requirements. Tell the
user beforehand how many workers that is and on which model; the model is the user's choice. Start at most four
together and the next ones as those finish: many at once can exhaust the memory of the
user's computer. When
the tool has no subagents, take one item at a time and write its candidates file before
opening the next.
