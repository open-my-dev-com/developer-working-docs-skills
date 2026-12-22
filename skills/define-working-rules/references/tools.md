# The tools of the team

The team talks and keeps things in tools outside the repository: a chat, a mail list, a
wiki, a drive, the customer's portal. An agent that is told "there was something about this
in Slack" must know which place to look in, whether it can get there, and what it may do
there. `tools.json` holds that.

## One entry per tool

```json
{ "key": "slack", "name": "Slack",
  "purpose": "Day to day talk in the team and with the customer's project members. Nothing is decided here: a decision goes to the decision register.",
  "url": "https://example-org.slack.com",
  "places": [
    { "name": "#shop-customer", "holds": "Questions to the customer and their answers", "id": "C0000000002" }
  ],
  "reach": { "by": "mcp", "name": "Slack connector", "checked_on": "2026-12-12" },
  "agent": { "read": "yes", "write": "ask", "note": "Never posts in #shop-customer." },
  "cite": "The link of the message (Copy link), with the date and who wrote it.",
  "secrets_kept": "The connector signs in as the person using it; no token is kept in the project." }
```

- `purpose`: what the team uses the tool for, and what it does not. "Nothing is decided
  here" is as useful as what is done there.
- `places`: the channels, spaces, folders, boards. `name` as people say it, `holds` as what
  someone would be looking for, `url` or `id` so that it can be opened without searching.
  List the places work passes through, not every channel that exists.
- `reach`: how an agent gets there. `mcp` (a connector), `cli` (a command), `browser`, or
  `none`. Look at what is connected in this session and try it once before writing
  anything but `none`; `checked_on` is the day it worked. A connection that might exist is
  `none`.
- `agent`: `read` and `write`, each `yes`, `ask` (only after the user agreed to that one
  action) or `no`. The user decides. Propose `read: yes, write: ask` for the team's own
  tools and `read: ask, write: no` for anything of the customer; never set `write: yes`
  yourself.
- `cite`: how something found there is pointed to from a document, so that every record
  names its source the same way.
- `secrets_kept`: where the credential lives (the connector, a password manager, an
  environment variable by name). Never the credential.

## What must not be shared

An address is seldom a secret: without an account of the tool it opens nothing. Some places
still should not be visible to everyone who can read the repository: a personal chat, a
channel about contracts or people, an address inside the customer's network.

Those go into `docs/local/rules/tools.json`, the same shape, on the person's own computer.
`docs/local/` is never committed (`init-dev-docs` set that up). An entry with the key of a
shared tool adds places to it; another key is a tool only this person lists. The renderer
writes them to `docs/local/rules/tools.md`, never into `docs/rules/`, and `rules.py where`
searches both.

Ask the user, for each place they name, whether everyone with the repository may see it.
When in doubt it is private.

## What is refused

The renderer refuses a field whose name says token, password, secret or key, a value that
looks like a known kind of token, and an address with a user name and password inside it.
If one was real, tell the user to revoke it: it has been on disk.

## Finding something

```bash
python3 <skill-dir>/scripts/rules.py where customer question
```

prints the tool and the place, the address, how to get there and what is allowed. When
nothing matches, ask the user where it is and add the place, so that the next person does
not have to ask.
