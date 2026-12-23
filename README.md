<h1 align="center">developer-working-docs-skills</h1>

<p align="center">A collection of Agent Skills for developers and AI FDEs (Forward Deployed Engineers) that manages a software project's working documents inside the repository. Requirements, design, test specifications, plans, and team rules are written the same way and managed by ID.</p>

<p align="center">
  <img alt="Agent Skills" src="https://img.shields.io/badge/Agent%20Skills-SKILL.md-0b6b5d">
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-d97757">
  <img alt="Codex plugin" src="https://img.shields.io/badge/Codex-plugin-412991">
  <img alt="Antigravity plugin" src="https://img.shields.io/badge/Antigravity-plugin-4285f4">
  <img alt="Python 3.9+, standard library only" src="https://img.shields.io/badge/Python%203.9%2B-stdlib%20only-3776ab?logo=python&logoColor=white">
  <img alt="13 languages" src="https://img.shields.io/badge/output-13%20languages-5d6b78">
</p>

<p align="center">English · <a href="README.ko.md">한국어</a> · <a href="README.ja.md">日本語</a></p>

<p align="center">
  <img alt="The flow of documents from requirements to design, test specifications, and progress management" src="docs/images/hero.png" width="820">
</p>

## Contents

- [What you need](#what-you-need)
- [Quick start](#quick-start)
- [Skills](#skills)
- [How it works](#how-it-works)
- [Output](#output)
- [Installation](#installation)
- [Languages](#languages)
- [Contributing](#contributing)

## What you need

Every skill works on the documents with Python scripts, so Python 3.9 or later is required. They use only the standard library, so there are no packages to install.

1. Check that it is installed.

   ```bash
   python3 --version      # Windows: python --version or py -3 --version
   ```

2. If the output is not `Python 3.9` or later, install it.

   | OS | Installation |
   |---|---|
   | Windows | Download the installer from [python.org/downloads](https://www.python.org/downloads/), run it, and select "Add python.exe to PATH" on the first screen |
   | macOS | `brew install python` or [python.org/downloads](https://www.python.org/downloads/) |
   | Ubuntu, Debian | `sudo apt install python3` |

3. Open a new terminal and run step 1 again to confirm that the version is shown.

## Quick start

<p align="center">
  <img alt="A figure showing four examples of what the user asks, what the agent does, and what is left in the repository" src="docs/images/flow.png" width="820">
</p>

### 1. Install the plugin

This is for Claude Code. For other tools, see [Installation](#installation).

```text
/plugin marketplace add open-my-dev-com/developer-working-docs-skills
/plugin install dev-docs@developer-working-docs-skills
```

### 2. Set up the project

Run this once per project. Call the skill by name, or just ask in words.

```text
/dev-docs:init-dev-docs
```

```text
Use the dev-docs skills to make the documents for this project.
```

It excludes personal folders from version control, records the document language, surveys what the project already has, and then proposes which documents to create and in what order. What happens next depends on the state of your project.

### 3-A. A new project

Build the documents in order, starting with requirements. You do not have to spell everything out at the start. Say what you want to do, and the skill asks for what it needs as it goes.

```text
/dev-docs:define-working-rules
I want to settle the rules for branch names and commit messages.

/dev-docs:discuss-requirements
The customer sent requirements like this. Could you take a look at them?
I have the minutes of the order change meeting and want to sort out the requirements from them.

I want to write up the order cancellation business process.
I want to design the system architecture.
Let's start the database design.
I want to design the order list screen.
```

### 3-B. A project already in progress

First move the existing code and documents into requirements.

```text
/dev-docs:extract-requirements
I want to sort out the requirements from the code and documents we already have.

Show me the files that no requirement covers
List the requirements read from the code that need confirmation
```

What is read from the code stays in an unreviewed state until you confirm that it is the behavior you intended. Once the requirements are in place, continue with design and test documents the same way as in 3-A.

### 4. While you work

```text
How was the change of delivery address decided, and what was the reason?
If REQ-ORD-002 changes, what is affected?
Create the materials for tomorrow's meeting with the purchasing team
Write the unit test specification for src/order/price.ts
Add an expired card case to IT-ORDR
Read the design of the order list screen and implement it.
```

Skills are chosen from the content of your request. To call one directly, type `/dev-docs:<skill name>`.

### 5. After you update the plugin

The documents you already have do not change by themselves when the plugin moves to a new version. When a session starts with the notice that the documents are at an older version, ask:

```text
dev-docs was updated. Bring the documents of this project up to the new version.
```

To call it directly, type `/dev-docs:upgrade-dev-docs`. From what the versions in between changed and from the checks of the new version, the agent makes a list of work and tells you what applies to this project. What the older rules never asked for and is therefore missing (the background of a question, the business need behind requirements) is filled in together with you; then every document is rendered again with the new version and the version is recorded. What you put off stays on record with the reason. Nothing is committed.

> [!NOTE]
> These skills are still being improved. If something goes wrong or does not work as you expected, please open an [issue](https://github.com/open-my-dev-com/developer-working-docs-skills/issues/new/choose).

## Skills

The only thing you must run is the project setup (`init-dev-docs`). For everything else, use only the skill for the document you need when you need it. Because every other document is based on the requirements, we recommend creating the requirements first.

The tables below show which skill is used for which request in each situation. The wording of the requests is only an example, and you can phrase them differently as long as the meaning is the same. The detailed procedure and rules for each skill are in the `SKILL.md` in its folder.

### Setup

The project setup is required, and you use the other three only when they apply.

| Skill | When | What you say |
|---|---|---|
| [`init-dev-docs`](skills/init-dev-docs) | The first time you use it in a project (required, once) | "Use the dev-docs skills to make the documents for this project." |
| [`define-working-rules`](skills/define-working-rules) | You want to settle the branch, commit, and review rules or the scope of team tools (optional) | "I want to settle the rules for branch names and commit messages." |
| [`define-coding-rules`](skills/define-coding-rules) | Before implementation, you want to settle the coding rules and the check commands (optional) | "I want to settle the coding rules." |
| [`adopt-company-format`](skills/adopt-company-format) | You must submit in a document format set by the customer or the company (only when it applies) | "I have to submit the requirements specification in this Excel format." |

### Requirements

The starting point is one of three, depending on the material you have. The design and tests that follow are based on the agreed requirements.

| Skill | When | What you say |
|---|---|---|
| [`discuss-requirements`](skills/discuss-requirements) | You have no organized material yet and need to settle the requirements through conversation | "I want to sort out the order change requirements." |
| [`write-requirements-spec-html`](skills/write-requirements-spec-html) | You have material such as the customer's request or minutes | "I have the minutes of the order change meeting and want to sort out the requirements from them." |
| [`extract-requirements`](skills/extract-requirements) | The project already has code or documents | "I want to sort out the requirements from the code and documents we already have." |
| [`track-decisions`](skills/track-decisions) | A decision has been made, or you want to check the questions waiting for an answer (other skills register open items here) | "The warehouse team answered. Picking starts one hour after payment." / "Show me the questions waiting for an answer." |
| [`write-business-process-html`](skills/write-business-process-html) | After the requirements are organized and before designing screens or APIs, you want to lay out the order and owners of the work | "I want to write up the order cancellation business process." |

> [!TIP]
> Questions in the decision register can be answered on the page itself. Ask "I want to answer the decisions on the page" and the agent gives you an address that only this computer reaches. On the page opened through it, pick an option and add a remark for each item and save; then say "I answered the decisions on the page, apply them" and the agent records the answers in the register and the documents they concern.

### Design

The kind of software does not matter. A project designs what it has: screen design where a person looks at and operates a screen, API design where one program calls another, database design where data is kept in a relational database. A screen need not be a page in a browser, and an API need not be HTTP.

Create only the designs you need. If you have to choose an order, we recommend architecture, database and code definitions, common UI, screens, APIs, modules, environment, and operations. This is because the earlier documents are the basis for the later ones.

| Skill | When | What you say |
|---|---|---|
| [`write-system-architecture-html`](skills/write-system-architecture-html) | You are deciding the system's components, technology, and infrastructure | "I want to design the system architecture." |
| [`write-database-design-html`](skills/write-database-design-html) | You are deciding what data to store | "Let's start the database design." |
| [`write-code-definitions-html`](skills/write-code-definitions-html) | A list of fixed values such as statuses, types, or reasons comes up (referenced together by the DB, screens, and APIs) | "I want to define the order status codes." |
| [`define-ui-design`](skills/define-ui-design) | Before designing screens, you are deciding colors, fonts, and components (once, before screen design) | "I want to settle the common design for the screens." |
| [`write-screen-design-html`](skills/write-screen-design-html) | You are deciding the items, behavior, and messages of each screen | "I want to design the order list screen." |
| [`draw-screens-in-design-tool`](skills/draw-screens-in-design-tool) | The screens of the screen design must also be drawn in a design tool (only when it applies) | "Draw these screens in Figma." |
| [`write-api-design-html`](skills/write-api-design-html) | You are deciding the APIs that screens or external systems call | "I want to design the order cancellation API." |
| [`write-module-design-html`](skills/write-module-design-html) | You are deciding the inside of a program: what each module is responsible for and holds, the steps of its work, and the calls between modules | "I want to design order cancellation module by module." |
| [`write-environment-design-html`](skills/write-environment-design-html) | Before actually building the environment, you are deciding the settings of each resource and the build order | "I want to do the environment build design." |
| [`write-operation-scenario-html`](skills/write-operation-scenario-html) | Before launch, you are deciding how to respond to failures, security incidents, and routine operations | "I want to sort out how to respond when a failure occurs." |

### Test

Use the skill that matches the test level. You write the specification first, carry out the tests, and then record the results in the same document.

| Skill | When | What you say |
|---|---|---|
| [`write-unit-test-spec-html`](skills/write-unit-test-spec-html) | You are implementing or fixing a single function or module | "Write the unit test specification for src/order/price.ts" |
| [`write-integration-test-spec-html`](skills/write-integration-test-spec-html) | You are checking that screens and APIs work together (after the screen and API design) | "I want to write the integration test specification for the order change." |
| [`write-system-test-spec-html`](skills/write-system-test-spec-html) | You are checking whole business flows and non-functional items such as performance and security | "I want to prepare the system test specification." |
| [`write-acceptance-test-spec-html`](skills/write-acceptance-test-spec-html) | The customer checks it themselves and records an acceptance verdict | "I want to prepare the customer acceptance test." |

### Project management

Use these whenever you need them, regardless of the stage.

| Skill | When | What you say |
|---|---|---|
| [`write-project-plan-html`](skills/write-project-plan-html) | You need to set the schedule and effort (after the scope of the requirements is set) | "I want to make the project plan." |
| [`prepare-meeting-brief`](skills/prepare-meeting-brief) | You have a meeting coming up with the customer or another team | "Create the materials for tomorrow's meeting with the purchasing team" |
| [`finish-implementation`](skills/finish-implementation) | You have asked for an implementation (it runs when the implementation ends, even if you do not ask) | "Read the design of the order list screen and implement it." |
| [`find-dev-docs`](skills/find-dev-docs) | You want to find a document or learn the impact of a change (any time) | "If REQ-ORD-002 changes, what is affected?" |
| [`upgrade-dev-docs`](skills/upgrade-dev-docs) | After you updated the plugin, to bring the documents you already have up to the new version | "dev-docs was updated. Bring the documents of this project up to the new version." |

### Preview

| | | | |
|---|---|---|---|
| <a href="docs/images/requirements-spec.png"><img alt="Requirements specification" src="docs/images/requirements-spec.png" width="200"></a><br>Requirements specification | <a href="docs/images/business-process.png"><img alt="Business process" src="docs/images/business-process.png" width="200"></a><br>Business process | <a href="docs/images/system-architecture.png"><img alt="System architecture" src="docs/images/system-architecture.png" width="200"></a><br>System architecture | <a href="docs/images/database-design.png"><img alt="Database design" src="docs/images/database-design.png" width="200"></a><br>Database design |
| <a href="docs/images/screen-design.png"><img alt="Screen design" src="docs/images/screen-design.png" width="200"></a><br>Screen design | <a href="docs/images/project-plan.png"><img alt="Project plan" src="docs/images/project-plan.png" width="200"></a><br>Project plan | <a href="docs/images/unit-test-spec.png"><img alt="Unit test specification" src="docs/images/unit-test-spec.png" width="200"></a><br>Unit test specification | <a href="docs/images/integration-test-spec.png"><img alt="Integration test specification" src="docs/images/integration-test-spec.png" width="200"></a><br>Integration test specification |

## How it works

The agent does not write HTML by hand. It reads the material, settles the content with you, and writes JSON under `source/`. A script then generates HTML and Markdown from that source, so the two formats never drift apart.

```mermaid
flowchart LR
    A["Code, existing documents,<br>conversation with the user"] --> B["Agent<br>(follows SKILL.md)"]
    B --> C["source/*.json<br>(source)"]
    C --> D["render_spec.py"]
    D -- "checks pass" --> E["HTML<br>reading, printing"]
    D -- "checks pass" --> F["Markdown<br>repository, diff"]
    D -. "error" .-> B
```

- **There is one source.** When you make a change, edit only `source/` and render again. Do not edit the HTML or Markdown directly.
- **The renderer checks.** If a required item is empty, if a reference points to a requirement or code value that does not exist, or if something is about to be confirmed without a basis, it does not produce the document and tells you why.
- **Documents are linked by ID.** A design points to the requirements it is based on (`REQ-ORD-002`), a test points to what it verifies, and screens and APIs point to a code set in the code definitions. When a requirement changes, you can find the documents it affects.
- **Nothing undecided is invented.** If there is no basis, the item stays undecided and is raised as a question in the decision register (`DEC-004`), recorded together with who should answer it.
- **Personal information is not put in the repository.** Raw conversations and meeting materials go in `docs/local/` and are excluded from version control. Secret values are not written down, only where they are stored.

## Output

Documents are written under the project's `docs/`, in one folder per document type.

```text
docs/
├── index.html            the page to move between the documents (two side by side when wanted)
├── INDEX.md              index of all the documents (for the agent)
├── README.md             how to read the documents and answer decisions on the page (for people)
├── rules/                working rules (coding rules under coding/)
├── meetings/             notes of meetings between people
├── requirements/         requirements specification
├── decisions/            decision register
├── processes/            business process
├── design/
│   ├── architecture/     system architecture
│   ├── database/         database design
│   ├── codes/            code definitions
│   ├── ui/               common UI design
│   ├── screens/          screen design
│   ├── api/              API design
│   ├── modules/          Module design
│   ├── environment/      environment design
│   └── operation/        operation scenarios
├── test/
│   ├── unit/             unit test specification
│   ├── integration/      integration test specification
│   ├── system/           system test specification
│   └── acceptance/       acceptance test specification
├── plan/                 project plan
├── formats/              how to write for each company format
└── local/                personal (excluded from version control): raw conversations, meeting materials
```

Every document folder has the same structure. Taking the requirements specification as an example:

```text
docs/requirements/
├── source/               source JSON. Edit only here
│   └── order(ORD)/REQ-ORD-002.json
├── requirements.html     HTML with everything in it. For search and printing
├── requirements.md       top-level Markdown document with the same content
└── md/                   Markdown for each item
    └── order(ORD)/REQ-ORD-002.md
```

### What is added to the project

Apart from the documents under `docs/`, the following appears or changes in the project.

| What | Content | When |
|---|---|---|
| `.gitignore` | Lines that exclude `docs/local/` and `.ai/tmp/`. In Subversion they go into the `svn:ignore` property | Project setup |
| `docs/devdocs.json` | The language of the documents and the date of the setup | Project setup |
| `.ai/tmp/` | Temporary files used only while a job runs, such as the survey. Kept out of version control | Project setup, and later while working |
| `AGENTS.md` | Project facts are added, and a summary of the working rules and coding rules goes inside marked blocks. A project that has a `CLAUDE.md` gets one line in it, `@AGENTS.md`, so that Claude Code reads the same file | After the text is shown and you approve it |
| Issue and PR templates, commit message check (`.githooks/commit-msg`) | Made in the formats the working rules set | When you ask for them |

Nothing is committed or pushed. Whether the files go into the repository is your decision.

### Bringing the skills into an existing project

A project under way has its own ways: instruction files the agent reads in every session, its own skills and rules, hooks, templates, documents. Installed on top of them, the agent gets instructions from two sides, and the same request could be answered by either. So the project setup inspects the project before it changes anything, and goes on only after you have decided about everything it found.

What the inspection looks for:

| What | Examples |
|---|---|
| Files already in a folder the skills write into | `docs/requirements/`, `docs/design/`, `docs/test/` |
| Documents in other places | `docs/architecture/`, `docs/design/` of another repository |
| Agent instruction files | `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` |
| The project's own skills, rules and agent definitions | `.claude/skills/`, `.claude/rules/`, `.claude/agents/` |
| Hooks and other plugins | Hooks in the project settings, plugins turned on |
| Issue and pull request templates | `.github/ISSUE_TEMPLATE/` |
| Other repositories inside the project | `backend/`, `frontend/` |

The agent reads each one and explains whether it overlaps with these skills, interferes with them, or is only material to read. You decide one of the following.

| Decision | Meaning |
|---|---|
| Archive | The files move, unchanged, to the same path under `docs/archive/`. The default for what is no longer used. Files that version control ignores move to `docs/local/archive/`, so that they do not show up as files to commit |
| Remove | The files are deleted. Only when you ask for removal yourself. Files under version control can be brought back from the history; files outside it are deleted only after you confirm once more |
| Take over | It stays for now, and the skill that writes a document on the same subject starts from it. Once carried over, it is archived or removed |
| Keep | It stays as the project's own. The skills of this plugin that would do the same are not used in that project |
| Turn off | Something that has to stop acting, such as a hook or another plugin. The agent says what to change and where; you turn it off |

- Files in a folder the skills write into have to be archived or removed for the setup to go on. For everything else any decision works.
- The script does not edit settings, hooks or instruction files. It moves or deletes only the files you decided about, and files under version control keep their history.
- Files inside another repository are not moved or deleted from here. They are cleared when that repository is set up on its own.
- The decisions are recorded in `docs/devdocs.json` and handed to every later session: what was kept, which skill takes over what, and what you still have to turn off.
- Nothing is committed or pushed.
- In a project that was not set up, no skill writes a document; it points you to the project setup first.

## Installation

This is a private repository, so your computer must have stored Git credentials that can read it. If you use the GitHub CLI, run `gh auth login` and then `gh auth setup-git`.

> [!NOTE]
> These skills were built with Claude Code as the reference. In other tools, they may not behave as you expect, depending on how the tool handles skills. If you run into such a case, please report the tool you used and the situation as an issue.

<details open>
<summary><b>Claude Code</b></summary>

```text
/plugin marketplace add open-my-dev-com/developer-working-docs-skills
/plugin install dev-docs@developer-working-docs-skills
```

To get a new version, run `/plugin marketplace update developer-working-docs-skills`.

</details>

<details>
<summary><b>Codex</b></summary>

```bash
codex plugin marketplace add open-my-dev-com/developer-working-docs-skills
```

Then select the `Developer Working Docs Skills` marketplace in Codex's plugin directory and install `dev-docs`. Get updates with `codex plugin marketplace upgrade developer-working-docs-skills`.

</details>

<details>
<summary><b>Antigravity CLI</b></summary>

```bash
agy plugin install https://github.com/open-my-dev-com/developer-working-docs-skills
```

Check the result of the installation with `agy plugin list`, and remove it with `agy plugin uninstall dev-docs`.

</details>

<details>
<summary><b>Gemini CLI</b></summary>

Gemini CLI installs skills one at a time. Clone the repository and run the install command for each skill folder.

```bash
git clone https://github.com/open-my-dev-com/developer-working-docs-skills.git
for dir in developer-working-docs-skills/skills/*/; do
  gemini skills install https://github.com/open-my-dev-com/developer-working-docs-skills.git --path "skills/$(basename "$dir")"
done
```

To install in the current project instead of your user profile, add `--scope workspace`.

</details>

<details>
<summary><b>Other tools (Cursor and others)</b></summary>

After cloning the repository, copy or link the skill folders into the location where your tool looks for skills. Many tools read `.agents/skills/` at the project level; check your tool's documentation for the user-level location.

```bash
git clone https://github.com/open-my-dev-com/developer-working-docs-skills.git
mkdir -p .agents/skills
cp -R developer-working-docs-skills/skills/* .agents/skills/
```

</details>

### Hooks

Three things run as hooks of the coding tool. In projects that do not use these skills, they do nothing.

| Hook | What it does |
|---|---|
| Document index | Updates `docs/INDEX.md` and `docs/index.html` when a session starts and passes the index to the agent. Writes `docs/README.md` once when it is missing, and keeps its list of what can be asked for up to date (each skill with a sentence to say, and whether that document is in the project) |
| Check after edit | When a document's `source/` file is edited, runs that document's checks and notifies the agent only if there is a problem |
| Work log | When you chose to keep one, appends every turn of your sessions, word for word, to one file a day under `.ai/work-log/`, so that a later session can look up what was said after a session ended without warning. You are asked once whether to keep it and for how many days; it takes up to 50 MB unless you set another limit, and the oldest days go first. It is personal, excluded from version control, and never used as the source of a document |

| Tool | Setup |
|---|---|
| Claude Code | Not needed. The hooks are included in the plugin |
| Codex | The hooks are included in the plugin. Codex asks once for review and trust, so run `/hooks` |
| Gemini CLI | Replace the paths below with the paths of the installed skills and add this to `.gemini/settings.json` |
| Other tools | The skills work without hooks. The document index is updated when you ask for it, and no work log is kept |

<details>
<summary>Gemini CLI hook settings</summary>

```json
{
  "hooks": {
    "SessionStart": [
      { "matcher": "*", "hooks": [
        { "name": "dev-docs-map", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/devdocs.py\" hook" },
        { "name": "dev-docs-rules-1", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/devdocs.py\" hook --part rules-1" },
        { "name": "dev-docs-rules-2", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/devdocs.py\" hook --part rules-2" }
      ] }
    ],
    "BeforeAgent": [
      { "matcher": "*", "hooks": [ { "name": "dev-docs-work-log-user", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/worklog.py\" hook" } ] }
    ],
    "AfterAgent": [
      { "matcher": "*", "hooks": [ { "name": "dev-docs-work-log-assistant", "type": "command", "command": "python3 \"<path-to-find-dev-docs>/scripts/worklog.py\" hook" } ] }
    ]
  }
}
```

</details>

## Languages

Table headings and guidance text in the documents come in 13 languages: English, Korean, Japanese, Chinese (Simplified and Traditional), Spanish, French, German, Portuguese, Italian, Russian, Vietnamese, and Indonesian. The document language is chosen when the project is set up, and the agent writes the body of the documents in that language.

> [!TIP]
> To fix an awkward expression, edit the relevant line in `skills/<skill name>/labels/<language>.json`. If you let us know through an issue or PR, we will incorporate it. To add a new language, just add a file in the same folder.

## Contributing

How to change or add a skill is in [CONTRIBUTING.md](CONTRIBUTING.md). For problems and suggestions from using the skills, pick an issue form. For anything about security, read [SECURITY.md](SECURITY.md) first.

## License

[Apache License 2.0](LICENSE). Copyright 2026 JangHyeonHo. The bundled Lucide icons are under the ISC License ([NOTICE](NOTICE)).
