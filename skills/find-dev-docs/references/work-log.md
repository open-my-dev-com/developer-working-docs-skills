# The work log

Read this when the user asks about keeping what was said in their sessions, when a session has to pick up what an earlier one did, or when the work log is to be turned on, off or cleaned.

## The work log

A session can end without warning, and the next one knows nothing of what was said. When
the person working here chose to keep a work log, a hook of the coding tool appends every
turn of their sessions, word for word, to one file a day under `.ai/work-log/`. Nobody
opens or closes it, and it is never committed. The session start tells you whether one is
kept, or that the person was not asked yet (then ask once, and record the answer).

```bash
python3 <skill-dir>/scripts/worklog.py set --keep yes --days 14    # 0 keeps it for good
python3 <skill-dir>/scripts/worklog.py set --keep yes --mb 200     # the room the whole log may take; 50 MB unless named, 0 for no limit
python3 <skill-dir>/scripts/worklog.py set --keep no
python3 <skill-dir>/scripts/worklog.py status
python3 <skill-dir>/scripts/worklog.py show --grep refund          # the turns that hold a word, with the turn before and after
python3 <skill-dir>/scripts/worklog.py show --day 2026-12-18 --last 10
```

- **Look there when you lack what was said**: the user speaks of something from an earlier
  session, or a job was cut off and its plan does not tell enough. Search by a word or read
  the end of a day; do not read whole days without a reason.
- **It is an aid to memory, not a record of the project.** What was decided lives in the
  requirements and the decision register. When the log shows something the user decided
  that is in neither, write it there now, with the conversation of that day as its source,
  and tell the user.
- **It is private.** It holds everything that was typed. No document names it as a source,
  and nothing is copied from it into a file that is committed. Each person chooses for
  themselves whether to keep one, for how many days and how much room it may take. When a
  session starts, days older than that are removed, and then the oldest days while the log
  takes more room than its limit; the file of today always stays. Change the choice whenever the user asks, and remove days that
  are there only with their word.
- Where the coding tool runs no hooks, no log is written; say so when the user asks for
  one there.

`docs/INDEX.md` says where each kind of document is, which files are the source and which
are generated, how to read the ids, the requirement areas with their counts, and the current
state (requirements by status, open questions and who they wait on, the latest discussion).

It is generated from the documents. Never edit it. Create or refresh it with:

```bash
python3 <skill-dir>/scripts/devdocs.py index
```

Run from the project root; `<skill-dir>` is the folder this file is in. When the tool's hooks
are active, the index is refreshed and handed to you at the start of every session, together
with the full lookup command, so you may already have it in context. If you do not, read
`docs/INDEX.md`; if the file does not exist, run `index` once to create it and tell the user
that you did.

Refresh the index after documents were added or changed in this session, so the next session
starts from the right picture.
