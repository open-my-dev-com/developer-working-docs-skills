# Writing up a meeting that took place

Read this when the user brings a meeting between people (notes, a recording, what they remember) to be written up.

## Writing up a meeting that took place

Meeting notes are for a meeting between people. When the user reports on one ("write up
today's meeting with the customer") and gives their notes or tells what was said:

- The file is `docs/meetings/<date>-<a few words>.md` (the day of the meeting), headed
  with the date, who took part with their party, and who reported it to you.
- The body has three sections, **Decisions**, **Open** and **Proposals**. Each entry is a
  heading (`#### D1. ...`, `#### O1. ...`, `#### P1. ...`) with, under it, who decided or
  has to answer, who reported it, the detail, and the requirement it affects. Write only
  what the user reports; do not fill in what the meeting "must have" agreed. Something the
  user is not sure about is an Open entry.
- Sensitive content stays out. What waits for someone is registered (`track-decisions`)
  with `Register: DEC-<n>` on the entry, and a decision that settles a registered item
  names it.
- Show the notes to the user; they are confirmed when the user says they are right in any
  words or goes on without correcting them. Then reflect them into the requirements, with
  the notes as the source (`{ "kind": "meeting", "label": ..., "ref": "docs/meetings/..." }`).

**What the user adds afterwards is not part of the meeting.** When the notes leave a gap
and you ask the user about it:

| The user's answer | Where it goes | Its source |
|---|---|---|
| "They also said X at the meeting" | Added to the notes, marked as reported by the user afterwards, and into the requirement | The meeting notes |
| The user decides it themselves, now | Into the requirement | The conversation, not the meeting |
| "I have to ask them" | A question in the decision register | |

Keeping these apart is what lets the project tell later what the other side said and what
was decided here.
