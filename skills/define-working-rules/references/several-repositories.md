# A project with several repositories

Read this when the project has more than one repository.

## A project with several repositories

Most projects have one repository, and then `vcs` at the top is all there is. When the
project really has several (a front end and a back end kept apart, a batch that stayed in
Subversion, a repository of the customer next to the team's own), each one is managed on
its own: list them under `repositories` in place of `vcs`.

```json
"repositories": [
  { "key": "web", "name": "Web shop", "holds": "The shop front end and its API.", "path": "../web",
    "vcs": { "system": "git", "hosting": "github", "url": "https://github.com/example-org/web", "default_branch": "main" } },
  { "key": "batch", "name": "Nightly batch", "holds": "The settlement batch taken over from the old system.",
    "vcs": { "system": "svn", "hosting": "other", "hosting_name": "Company Subversion server",
             "layout": { "trunk": "trunk", "branches": "branches", "tags": "tags" } } }
]
```

- A rule holds for every repository unless it says `"repositories": ["web"]`. The renderer
  expects the needed topics for each repository by its own version control, so a Git
  repository and a Subversion one each get their branch, commit, review and merge rules.
- `formats.json` may give a format per repository under `"repositories": { "web": { "branch": ... } }`;
  what is given there stands in place of the shared one for that repository.
- `path` is where the repository is checked out, relative to this project, when the team
  keeps them side by side. It is only used to write and compare generated files.
- Every command of `rules.py` but `look` then takes `--repository <key>`: the block for
  agents and the templates are generated per repository and written into that repository
  (`rules.py agents --repository web --write ../web/AGENTS.md`,
  `rules.py templates --repository web --write`, with `--into <folder>` when there is no `path`).
- Do not split one repository into several entries to give its folders different rules;
  that is a rule with a condition in its sentence.
