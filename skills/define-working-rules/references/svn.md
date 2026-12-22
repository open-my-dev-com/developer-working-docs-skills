# Rules for a Subversion repository

Subversion is not Git with other words. There are no local commits: a commit is on the
server at once and has a revision number that counts for the whole repository. A branch is
a copy inside the repository. There is no built-in change request. So the questions differ.

Source for the facts below: Version Control with Subversion (the "svnbook"),
https://svnbook.red-bean.com/ , chapters Branching and Merging, Locking, and the reference of
properties. Check the chapter for the server's version when a detail matters.

## What to settle

| Topic | Question to the user | Smallest proposal |
|---|---|---|
| `branch` | What is the layout: where are `trunk`, `branches` and `tags` in this repository? | Read it with `rules.py look` and `svn ls`; do not assume the usual names |
| `branch` | Is work done on `trunk` directly, or on branches? For which kind of work? | Small changes on `trunk`; a branch only for work that takes longer than a few days or must not reach others half done |
| `commit` | What must a log message say? What must hold before a commit, since it reaches everyone at once? | The issue reference and what changed; the build and the tests pass locally before every commit |
| `review` | Where and when is a change reviewed? Before the commit (a patch, a review tool), or after it (reading the revision)? | Ask. Subversion gives no answer by itself |
| `merge` | Who merges a branch back to `trunk`, and how is `trunk` kept merged into a long branch? | The person who owns the branch, after review; the branch takes the changes of `trunk` regularly |
| `release` | How is a release marked? | A copy under `tags/`; nobody commits to a tag afterwards |
| `issue` | How does a log message name the issue? | The issue number at the start of the log message |
| `other` | Are files locked before editing (binary files such as spreadsheets or images)? | Only files that cannot be merged, marked with the property `svn:needs-lock` |

## Things Git users get wrong here

- **Ignoring files** is a property on a directory, `svn:ignore`, not a file like
  `.gitignore`. The private folders of this plugin (`docs/local/`, `.ai/tmp/`) are ignored
  that way; `init-dev-docs` checks it and sets the property. To change the property by hand
  use `svn propedit svn:ignore <folder>`: `svn propset` replaces the patterns that are
  already there.
- **Merge tracking** is kept by Subversion in the property `svn:mergeinfo`. Nobody edits it
  by hand.
- **Templates**: there is no template file the server reads. The commit message format is
  the rule; a check on the server (a pre-commit hook) can enforce it, and that is set up by
  whoever runs the server. Write down that it is wanted; do not write hook scripts.
- **A change request template** has no place either. `rules.py templates` puts the texts
  under `docs/rules/templates/` for whatever review tool the team uses.

## Formats

- `branch`: the path under the branches folder (`branches/<issue number>-<short-name>`).
- `commit`: tested against the first line of the log message.
- `tag`: the path under the tags folder.
