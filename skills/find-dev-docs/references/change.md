# What a change touches

Read this when a requirement or a decision changed, or before one is changed: which documents name it and have to be looked at again.

## What a change touches

Every design document, the plan and the decision register name the requirements they rest
on. When a requirement changes, those places may no longer be right, and nobody remembers
all of them.

```bash
python3 <skill-dir>/scripts/devdocs.py impact REQ-ORD-001
python3 <skill-dir>/scripts/devdocs.py impact DEC-011
python3 <skill-dir>/scripts/devdocs.py stale
python3 <skill-dir>/scripts/devdocs.py untested
```

- `impact` lists everything that names a requirement: process steps, screens, APIs, architecture parts,
  entities and attributes, resources of the environment design, operation scenarios, plan tasks, test specifications, other requirements, and items of
  the decision register. For each place it says whether the document is a draft
  or was confirmed, and whether it was confirmed **before** the requirement's last change.
- `stale` lists, for the whole project, the places in confirmed documents that name a
  requirement which has changed since, or was retired.
- `impact DEC-011` does the same for an item of the decision register: whether it still
  holds (or was replaced, rejected or withdrawn, and by which item), and every file under
  `docs/` that names it, apart from mentions in a history. `stale` also lists every place
  that names, as a basis, an item that no longer holds; each document's own renderer
  refuses those too. Test specifications are free text and are not searched for this.

- `stale` also lists the confirmed database, screen and API designs and the confirmed
  modules that point to a code set which is not what it was when they were confirmed, with
  what is different (a value added or removed, a name or stored value changed, a value
  retired, other allowed changes). Such a design still renders, with the new values, but
  nobody decided what the screen shows for the new value, what the API does with it or
  which step of the module handles it. `seen` records what each code set held, together
  with the requirements, so run it when a design is confirmed and again after it was
  looked at.
- `untested` lists the requirements that no integration, system or acceptance test case
  names (under `verifies`, or under `covers` in an acceptance case), with the count per
  level, and the cases that name a requirement which is gone. A requirement in the list is
  not necessarily a gap (it may be checked by a unit test or a review):
  go through it with the user and do not write cases to empty the list.
- `untested` then lists, when the project has a module design, the modules and the
  operations that no unit test specification names under `modules`, with the count, and
  the specifications that name a module or an operation which is gone. A specification
  that names a module without `operations` stands for all its operations. One that names
  its module only in words under `target` is not counted, since words are compared with
  nothing: its render warns and says what to write. A module in the list is not
  necessarily a gap either (one with no rule of its own may be shown to work by an
  integration test). A project without a module design gets no second list.

Use `impact` when the user is about to change a requirement ("what would this affect?"),
and right after one changed. Use `stale` when asked whether the documents are up to date;
the index at session start gives the count.

What it tells you and what it does not:

- **Confirmed before the change**: someone has to look at that place again. It may need a
  change, or it may still be right. Listing is not the end of it: offer to carry the change
  through now, document by document, with the skill that owns each (each has a section
  "When a requirement changed"). When a document is confirmed again its date moves on and
  the place drops off the list. Do not edit a document from this skill, and do not clear
  the list by touching dates.
- **Code**: when the requirement says where it is built, those files are listed, and whether
  the code was last looked at before the change. (`extract-requirements` records this for
  an existing project, `finish-implementation` at the end of new work.) Changing the code is the developer's work;
  the test specifications are then brought up to date from the changed code with the test
  skills. A test specification is therefore reached through the code, not listed by
  requirement, unless it happens to name the id.
- **In progress**: the document is still being written; point its author to the change.
- **Waiting register items**: a question or proposal about this requirement is open. The
  change may answer it or make it pointless; say so.
- **Which came first** is decided exactly when the document recorded, at its confirmation,
  how many changes each of its requirements had had (`devdocs.py seen <document>`, run by
  the skill that confirms it). A document without that record is compared by date, and a
  change on the very day of the confirmation is listed as one to look at, marked "order
  not recorded": better looked at once too often than missed.
- It follows ids, not meaning. A place that depends on a requirement without naming it is
  not found.
