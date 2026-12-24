# What is settled once for all screens

`project.json` of the screen design: the messages and rules common to all screens, and the requirements that need no screen. Read it before you write or change `project.json`, and before you write on one screen something that holds on every screen.

## Messages common to all screens

What can happen on any screen (the session ended, the server failed, no permission) is
written once in `project.json` under `messages` (`key`, `tone`, `where`, `text`, `when`,
`then`: what happens after) and shown in the index. Do not repeat it per screen. Like
everything else it comes from the requirements or from the user, not from habit.

## Rules common to all screens

What a builder would otherwise ask on every screen is settled once in `project.json`:

```json
"wait_seconds": 10,
"rules": [
  { "title": "Dates and times", "rule": "Shown in the time of Korea (UTC+9), whatever the offset of the value received." },
  { "title": "A message after moving", "rule": "When an action leads to another screen, its message is shown on that screen." } ]
```

Typical matters: the time zone dates are shown in, where the message of an action appears
when the action leads to another screen, what the address of a screen carries so that it
can be loaded again, how long a screen waits for an API. How a thing looks (which
component shows a message, what a confirming dialog looks like) is not written here but
in the common UI design. Ask the user for each rule; when a screen raises such a question
for the first time, settle it here and not on that screen.

## project.json

```json
{
  "title": "Online shop: screen design",
  "lang": "en",
  "summary": "The screens of the admin site for orders, and sign-up.",
  "no_screen": [ { "id": "REQ-ADM-009", "reason": "A nightly job; nobody operates it." } ]
}
```

`no_screen` lists functional requirements that need no screen, with the reason; any other
functional requirement no screen serves is reported. `ui_root`, `codes_root`, `requirements_root`,
`decisions_root` only when those documents are not under `docs/`. `labels` for a language
that has no file under `labels/`. `messages`, `rules` and `wait_seconds` are described
under "Messages common to all screens" and "Rules common to all screens".
