# Private folders

The folders that are never committed, what each holds and how the setup keeps them out of version control. Read it at the setup, and when a question about what is committed comes up.

## Private folders

Three folders are never committed:

| Folder | Holds | Lives |
|---|---|---|
| `docs/local/` | A person's own files, such as material for a meeting | As long as they want |
| `.ai/tmp/` | Files a skill needs only while a job is under way, such as the survey | Until the job is done |
| `.ai/work-log/` | The work log of a person who chose to keep one: what was said in their sessions | The days they chose |

**Ask once whether a work log is kept.** A session can end without warning, and the next
one does not know what was said. A work log is every turn of the sessions in this project,
word for word, one file a day, kept on this computer and never committed, so that a later
session can look it up. It holds everything that is typed, so the person decides: ask them,
with two named answers, whether to keep one and for how many days (14 is usual, 0 keeps it
for good), and record the answer. The log takes up to 50 MB, the oldest days going first
when it is full; say so, and set another limit with `--mb` when they name one:

```bash
python3 <skill-dir>/../find-dev-docs/scripts/worklog.py set --keep yes --days 14
python3 <skill-dir>/../find-dev-docs/scripts/worklog.py set --keep no
```

The choice is each person's own and is kept beside the log, not in the settings the team
shares. Someone who joins later is asked at their first session.

Ask the user which language the documents are written in and who is setting the project
up, then:

```bash
python3 <skill-dir>/scripts/init.py setup --lang ko --by "Kim"
```

`--by` is the name of the person you are working for, as their colleagues know them. Take
the one git has for them (`git config user.name`) when there is one; otherwise ask them.
It is never a word for a role ("developer", "user") and never the name of a tool: the
setup refuses those. The name is also kept for this computer (`docs/local/person.json`,
not committed), and every entry made here is recorded under it, also after version control
is set up or changed. Each other person on the project is asked for theirs at their first
session.

In a git repository the command checks that git ignores both folders, adds the rules to
`.gitignore` when they are missing, and stops with `not set up` when git would still see
them. In a Subversion working copy it does the same with the property `svn:ignore` on
`docs/` and `.ai/`: those two folders have to be under version control for the property to
exist, so when they are not it stops and prints the command for the user to run (it does
not add folders to version control itself), and it also stops when a private folder is
itself versioned. Pass every `NOTE:` line on to the user: that `.gitignore` was changed and should be
committed, or that files under these folders are already tracked. When it stops, do not
work around it; tell the user what the message says.

It writes `docs/devdocs.json` (the language, and when and by whom the project was set up).
That file is committed: it is how everyone's tools know the project is set up.
