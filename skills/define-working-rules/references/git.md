# Rules for a Git repository

What has to be settled, the smallest set of rules that works, and what to ask. Present the
smallest set as a proposal; add more only when the user says the team needs it.

## What to settle

| Topic | Question to the user | Smallest proposal |
|---|---|---|
| `branch` | Where does work happen, and where does it end up? | Every change on a short branch taken from the default branch, one branch per issue, deleted after merging |
| `branch` | Are there long-lived branches besides the default one (develop, release, a branch per environment)? | None. Add one only when the user names what it is for |
| `commit` | What must a commit message say? | First line: what changed, with the issue reference at its end. One logical change per commit |
| `review` | Who looks at a change before it is merged, and how many? | One other person approves every change |
| `merge` | How is an approved change merged (merge commit, squash, rebase), and by whom? | Ask. The three leave different histories and teams hold strong views; do not pick |
| `merge` | What has to pass before merging (tests, checks)? | What the project already runs; nothing invented |
| `release` | How is a release marked? | A tag on the default branch. Ask for the form of the tag |
| `issue` | Is every change tied to an issue? How is a requirement named in it? | Every change has an issue; the issue names the requirement ids it serves |
| `agents` | What may an agent do on its own (commit, push, open a change request, merge)? | Commit on a branch. Push, change request and merge only when told to for that change |

A named branching model (Git Flow, GitHub Flow, trunk-based) is shorthand, not a rule.
When the user names one, write out the rules it means for this team, sentence by sentence,
and have them agreed: two teams that both "use Git Flow" rarely do the same thing.

## Reading the repository first

`rules.py look` prints the remotes, the default branch, the branch names, the last commit
subjects, how many merge commits there are and the tags. From these you can see a habit:
branch names that all start with `feature/`, subjects that start with an issue number,
no merge commits at all (squash or rebase). Say what you see and ask whether it is the rule.
A habit seen in the history is entered with `source` kind `repository` in the history of
`project.json`, and each rule still needs a person's agreement.

## Formats

- `branch`: the shape in words, a regular expression, right and wrong examples. Keep the
  pattern as loose as the rule: if the rule does not limit the length, neither does the pattern.
- `commit`: the pattern is tested against the first line only. Do not let the line start
  with `#` (as in `#123 Fix ...`): to git a line that starts with `#` is a comment, and it
  is dropped when the message is written in an editor. Put the issue reference at the end
  or after a word. The renderer refuses such an example.
- `tag`: when releases are tagged.

## What is not in the repository

Branch protection, required approvals and required checks are settings of the hosting
service. This skill writes them down as rules ("`main` accepts changes only through an
approved change request") and tells the user that someone with admin rights has to set
them; it does not change settings.
