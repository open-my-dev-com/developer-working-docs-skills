# Security

English · <a href="SECURITY.ko.md">한국어</a> · <a href="SECURITY.ja.md">日本語</a>

## What the skills do on your machine

- Every script is Python and uses the standard library only. Nothing is installed, and no script connects to another computer. One script, the answer server of the decision register, listens on this computer only (127.0.0.1) while the user has it running, so that waiting decisions can be answered on the page; it takes a write only from a page it served itself and accepts nothing but an answer to a waiting item.
- The scripts read and write files inside the project they are run in. They run `git` or `svn` to read the state of the project, and a Chromium-based browser, when one is installed, to take pictures of screen mock-ups and to print a meeting brief.
- The hooks run these scripts at the start of a session, after a source file of a document is edited, and while a requirements discussion is open. In a project without the working documents they do nothing.
- Nothing is committed or pushed. Conversation transcripts and meeting material stay in `docs/local/`, which is kept out of version control. Tokens and passwords are refused in the documents; only where they are kept is written down.

## Supported versions

Fixes go into the latest release. Update the plugin to receive them.

## Reporting a problem

If you find something that could expose data or run something it should not, do not describe it in a public place.

- Where the Security tab of this repository offers "Report a vulnerability", use it.
- Otherwise open an issue in this repository with the "Security problem" form. It asks for the version of the plugin, the tool you use (Claude Code, Codex, ...), and the steps that show the problem.
