# What the project already has

Read this at the setup of a project that is not new: it has its own instructions, skills, rules and documents, and the setup works with them.

## Contents

- What the project already has

## What the project already has

A project that is not new has its own ways: instructions the agent reads in every session,
skills, rules, hooks, templates, documents. Some do what these skills do, some act at the
same moment and say otherwise, some are only material to read. Set up on top of them, the
agent would get instructions from two sides and the same request could be answered by either.
So the first `setup` looks before it touches anything, and stops with `not set up` until the
user has decided about every finding.

```bash
python3 <skill-dir>/scripts/init.py inspect
```

It writes and changes nothing, so it can be run just to look. It lists what it found by name
and place, each with a number (`F-01`), a kind, and what can be done about it:

| Kind | What it is |
|---|---|
| `folder` | Files in a folder the skills write into (`docs/requirements/`, `docs/design/`, `docs/test/` and so on). A render would overwrite them, so they have to leave: archive or remove |
| `documents` | Documents elsewhere under a `docs/` folder, with a guess at their subject |
| `instructions` | `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` and the like |
| `rules`, `skills`, `agents` | The project's own, under `.claude/`, `.agents/`, `.codex/`, `.cursor/` |
| `hooks`, `plugins` | Hooks in the settings of the project and other plugins turned on for it |
| `support` | Other folders in the agent's folder (`.claude/hooks/`, `.claude/scripts/`, older copies): hook scripts and helpers the project's hooks, skills or instructions may call |
| `templates` | Issue and change request templates |
| `repository` | A repository inside this one (a multi-repository project). What is found inside it is listed too, and marked |

The script does not judge. **You do, by reading**: open what each finding holds, far enough to
say what it does. A skill named `intake` may take in requirements or parcels. Then tell the
user, in their words and briefly, grouped so that it can be decided in a few answers:

- what it is and what it does today,
- how it meets the skills: it **overlaps** (does what a skill does, or settles what a skill
  settles), it **interferes** (acts at the same moment, or tells the agent something a skill's
  steps contradict), or it is **material** (only read),
- what you propose, and what that means for their work tomorrow.

**Ask first which way of working leads.** An instruction file that tells the agent what to do in
every session (a skill to run at the start, a pipeline every request goes through, who may
write code) interferes by its nature, and so do the rules, skills and hooks it stands on. You
are reading it under its own instructions while you judge it, so do not settle the matter by
recommending that all of it is kept. Say plainly that the project has a way of working of its
own, name what it prescribes, and ask the user one question before the rest: do these skills
replace it, work under it for the documents only, or is that still open? The proposals for the
single findings follow from the answer. Where a rule of the project would stop the work (a
change needs an issue, a rule needs approval), tell the user so; it is theirs to waive.

What can be decided:

| Decision | Meaning | Who carries it out |
|---|---|---|
| `archive` | The files move, unchanged, to `docs/archive/` under their path. The default for what is no longer used | The script, with version control (`git mv`, `svn mv`) where the files are tracked |
| `remove` | The files are deleted | The script. **Only when the user asked for removal in so many words**; never your proposal for something the user has not read about. Tracked files can be brought back from the history; files version control does not track are kept until the user confirms again (`apply --untracked-too`) |
| `take-over` | It stays for now. The skill that writes a document on the same subject starts from it, and afterwards it can be archived or removed | The skills, later |
| `keep` | It stays as the project's own. The skills that would do the same are not used in this project | Nobody: it is recorded |
| `off` | It has to stop acting (a hook, another plugin) | **The user**, or you when the user tells you to. Say exactly what is to change and where. The script changes no settings, hooks or instructions |

```bash
python3 <skill-dir>/scripts/init.py decide F-03 F-04 --relation overlaps --as archive --note "replaced by the working rules"
python3 <skill-dir>/scripts/init.py decide F-08 --relation interferes --as off
python3 <skill-dir>/scripts/init.py split F-05                      # decide about its files one by one
python3 <skill-dir>/scripts/init.py setup --lang ko --by "Kim"      # carries out archive and remove, then sets up
```

- **A finding can be decided part by part.** When the user wants to keep some rules and archive
  the rest, or one skill of six, split the finding: `init.py split F-04` lists each file (each
  skill, for a skills folder) as a finding with a number of its own. Do not move single files
  by hand to get the same result: what you move yourself is in no record.
- **Hooks are turned off before their files move.** A hook whose script is gone fails at every
  prompt or at the end of every session. The listing says when hooks in a settings file call
  files of a finding, and `apply` leaves such a finding alone until the user has taken those
  hooks out of the settings. So the order is: the user edits the settings, then `init.py apply`.
- **Inspect first, then act.** Do not remove or move anything by hand before the inspection has
  run and the user has decided: what is gone before it was listed is in no record.
- **Settings are the user's.** The script never edits a settings file, a hook or an instruction
  file. Edit one yourself only when the user told you to clean it up, change only what they
  named, and report afterwards what you took out, key by key, so that they can check it in the
  diff. Permissions, and anything you are unsure belongs to the old way of working, you leave
  and name.
- **Another repository inside the project is read only from here.** Read its files; do not
  switch its branch, pull, stash or commit in it. To see what its main branch holds, use
  `git -C <folder> show <branch>:<path>`, which changes nothing. A switched branch restarts a
  running development server and can hide the user's work.
- **Do not edit `docs/devdocs.json` by hand.** To add what the user said later about a decided
  finding (where a removed document can still be read, for example), use
  `init.py note F-11 "text"`. It leaves the decision and what was done as they are.
- **Links.** After moving or removing, `apply` prints a `LINK:` line for each document left in
  the project that still names a file that is gone (a README pointing at a removed design, for
  example). Tell the user which ones; mend a link only where the new place is known.
- Something the inspection did not list, and that the user wants archived or removed too, is
  not yours to move quietly. Name it to the user, and move it only on their word, with version
  control (`git mv`), saying afterwards what you moved where.
- `decide` answers with the number and the place it recorded (`F-03 .claude/rules: overlaps,
  archive`). Read that line: it is the check that the number meant what you thought.
- Record only what the user said. A finding the user has not answered stays undecided, and the
  setup stays stopped; do not decide `keep` for the rest to get past it.
- Files inside another repository are not moved or removed from here: for them only
  `take-over` and `keep` can be decided. Clearing them is done by setting that repository up
  on its own.
- Files that version control is told to ignore (a person's notes, local settings) were kept out
  of the repository on purpose. The listing says how many a finding has. Archived, they go to
  `docs/local/archive/`, which is ignored too, not to `docs/archive/`, where they would show up
  as new files to commit. Tell the user where they went.
- Nothing is committed. The user reviews the moves and removals and commits them. Tell them
  that an archived skill, rule or instruction file stops being loaded once it has moved.
- The decisions are written to `docs/devdocs.json`, and the index of the documents hands them
  to every later session: what is kept (and which skills are therefore not used), what is to
  be taken over by which skill, what the user still has to turn off. `inspect` can be run
  again at any time; decisions are kept, new findings are added. Nothing is written to the
  project before the first `decide`. Later, when a skill's
  document carries what a taken-over file held, `decide` it as `archive` or `remove` and run
  `init.py apply`.
- `setup --archive` is the short way when the only findings are files in the skills' folders.
