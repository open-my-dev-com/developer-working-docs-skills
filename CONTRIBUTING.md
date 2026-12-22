# Contributing

English · <a href="CONTRIBUTING.ko.md">한국어</a> · <a href="CONTRIBUTING.ja.md">日本語</a>

This guide is for people who change or add skills in this repository. It covers the repository layout, skill checks, releases, and how to add a skill.

## Repository layout

```text
.
├── skills/               Skill sources. One folder per skill
├── agents/               Review agents for Claude Code (language review, feasibility review)
├── hooks/                Hook settings and post-edit check scripts
├── evals/                Skill check cases
├── tools/                Maintenance scripts (label checks and translation apply)
├── docs/images/          Images used in the README and the scripts that generate them
└── .claude-plugin/, .codex-plugin/, .agents/plugins/, .antigravity-plugin/
                          Plugin manifests for each tool
```

A single skill folder is organized as follows. Skills that do not produce documents have no `labels/` or `assets/`.

```text
skills/write-requirements-spec-html/
├── SKILL.md              Procedure and rules
├── scripts/              Validate the source JSON and render it to HTML and Markdown
├── labels/               Labels for each language
├── references/           Reference material, read only when needed (if present)
└── assets/example/       Example source and rendered output
```

The repository root is the `dev-docs` plugin in every tool, and each tool reads `skills/` as that plugin's skills.

## Skill check cases

`evals/` contains cases for `claude plugin eval` (Claude Code). Each case consists of a request a user might type and the criteria for grading the result. The cases check that a skill does not make things up when it has no basis, and that a request reaches the skill responsible for it. Run them after changing a skill. Running them uses your own model usage.

```bash
claude plugin validate .                               # Validate the plugin structure
claude plugin eval .                                   # All cases
claude plugin eval . --case api-without-basis --runs 1 --ablation none
claude plugin eval . --tag writes --scaffold --allow-tools Write Edit Bash   # Cases that actually write documents
claude plugin eval . --tag fixture --scaffold --allow-tools Bash             # Cases that start from prepared files
python3 tools/labels.py check                          # Missing labels and placeholders in language files
python3 tools/escape_test.py
python3 tools/smoke.py                           # Hostile text in a source must not become markup in the HTML
python3 tools/descriptions.py                          # Skill frontmatter (valid YAML, description in English only and within 1024 characters)
```

## Releases

Changes are collected on the `develop` branch and reach `main` together, as one version. Open a pull request against `develop`, with a short list of what could go wrong with the change, what was checked and what was not. In `CHANGELOG.md` and in the upgrade notes, write under `## Next`. Merging into `develop` releases nothing. When `develop` is merged into `main`, `## Next` is given its version number, the version in the manifests is raised once, and that merge is the release. Only a repair that cannot wait goes to `main` directly.

Users who have already installed the plugin receive new content only when the plugin version changes. When you merge a change meant for users into `main`, bump the version along with it.

```bash
python3 tools/version.py            # Current version. Confirms the three manifests match
python3 tools/version.py 0.3.0      # Change the version in all three manifests together
```

| Part to bump | When |
|---|---|
| Third (0.2.0 → 0.2.1) | Bug fixes and label fixes. Documents you have already made are not affected |
| Second (0.2.0 → 0.3.0) | Adding a skill or adding a field to the source format. Documents you have already made still render as before |
| First (0.x → 1.0.0) | A change that requires fixing the source of documents you have already made |

For each version, also write a section in `skills/upgrade-dev-docs/references/upgrade-notes.md`: what the version asks of a project that already has documents (or "Nothing to do"). `upgrade.py look` shows it to the agent in such a project, and `tools/version.py` fails without it.

Record what changed in `CHANGELOG.md` for each version, and tag the merged commit in the form `v0.3.0`.

## Adding a skill

1. Create `skills/<skill-name>/SKILL.md`. The folder name and the `name` value must match, and use only lowercase letters, digits, and hyphens.
2. Make it usable across tools. In the frontmatter, use the standard fields `name` and `description`, refer to files inside the skill by paths relative to the skill folder, and do not depend on features that exist in only one tool.
3. Add one row to the skill table in every README (`README.md`, `README.ko.md`, `README.ja.md`).
4. If the plugin description needs to reflect the change, update the manifest for each tool.
5. At the repository root, validate with `claude plugin validate .`.
6. Bump the version according to the criteria in [Releases](#releases) and record it in `CHANGELOG.md`.

## License of contributions

What you contribute is provided under the Apache License 2.0, the license of this repository ([LICENSE](LICENSE)).
