---
name: prepare-meeting-brief
description: Prepares the material for one meeting as slides to show the other side, as a self-contained HTML deck and a PDF. First works out who the meeting is with, what it is about and what kind of meeting it is (a requirement that turned out to have a problem, new requirements to settle, decisions to get, progress to share), then searches the working documents for what that meeting needs, the questions and proposals waiting on those people, the requirements concerned and what a change would touch, what is not settled yet, what is blocked and by when an answer is needed. Reads material the user brings first and checks it against the documents. Every slide names its source. The material is private and kept under docs/local/meetings/<date>/. Use when the user has a meeting coming up and asks to prepare for it, wants material, slides or a deck for a customer or team meeting, or asks what has to be confirmed with someone at that meeting. Reflecting what the meeting decided is left to the requirements and register skills.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Material for a meeting

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

A meeting is prepared for its own subject. There is no standard deck: what goes in depends
on who is in the room and what the meeting is meant to settle. So this skill first
understands the meeting, then looks through the working documents for what that meeting
needs, and only then lays it out as slides the other side can be shown.

The slides are drawn from the documents; they are not a new source. Nothing is decided by
putting it on a slide, and what the meeting decides is reflected afterwards by the skills
that own the documents (see "After the meeting").

## 1. Understand the meeting

Work out three things, from what the user said first; ask only for what is missing, in one
message:

- **Who it is with.** The party and, when known, the people: a team of the customer, a team
  in the company, another vendor. Use the names in the requirements' `stakeholders.json`
  and in the decision register, so that what waits on them can be found.
- **What it is about.** The subject in the user's words (order cancellation, the payment
  provider, the go-live date).
- **What kind of meeting it is.** One or more of:

| Kind | The meeting is there to | Look for |
|---|---|---|
| `problem` | Deal with a requirement that turned out wrong, unworkable or in conflict | The requirement and its history; what names it (`find-dev-docs`, `devdocs.py impact`); whether it is built; register items about it |
| `new` | Settle requirements that do not exist yet | What is already agreed on the subject; requirements still `unreviewed` or without acceptance criteria; open entries of earlier discussions; what looks missing next to what is there |
| `decision` | Get answers and approvals | Waiting register items for these people (`track-decisions`, `--waiting`), their options and effects, what is blocked, `needed_by` |
| `status` | Share where things stand | Requirements and decisions changed since the last meeting; the plan's milestones and whether dates hold |

The kinds are a guide to where to look, not boxes. A meeting about a problem usually ends
in a decision to ask for.

### What the user brings

The user often has material of their own for the meeting: an agenda, slides they made, a
document or mock-up from the customer, notes of what they want to raise. **Ask whether they
have any before you gather anything**, and look in the meeting's folder
(`docs/local/meetings/<date>/`) for files already there. Then:

- **Read it first.** It tells you what the meeting is really about better than a one-line
  request does. For a format you cannot open with the tools at hand, say so and ask for
  the text or an export; do not guess from the file name.
- **Their material leads; yours fills in.** Do not rebuild what they already made. Agree
  with the user which it is to be: slides that go with theirs (only what theirs lacks), or
  one deck that takes theirs in. If they only want a check, give the findings in the chat
  and make no deck.
- **Check it against the documents** and tell the user, before the meeting, where the two
  differ: a figure, a rule or a date in their file that the requirements, the plan or the
  register state differently; something their file treats as settled that is still
  waiting, or the reverse; a question for these people that waits in the register and
  their file does not raise. Do not decide which side is right, and do not correct either.
  The user decides what goes into the meeting; if a document turns out to be the one that
  is wrong, it is changed afterwards by the skill that owns it.
- **Their files are theirs.** By default write yours beside them under another name and
  leave theirs alone. The renderer refuses to write over an `.html` or `.pdf` of the same
  name that it did not make itself; give the brief another file name then. Sometimes the user wants the content put into their own document
  instead (a page added to their slides, a section to their agenda). Do that only when
  they ask for it, and only after a backup:

  ```bash
  python3 <skill-dir>/scripts/backup.py docs/local/meetings/2026-12-15/agenda.pptx
  ```

  It copies the file into a `backup/` folder beside it, with the time in the name, and
  compares the copy with the original. Go on only when it prints `backed up`; if it does
  not, do not touch the file. Take a new backup before each round of changes, never delete
  or overwrite a backup, and tell the user where it is. Then add what was agreed and
  nothing else: do not restyle, reorder or reword what they wrote. If you cannot edit that
  format without risk of damaging it, say so and hand over the content for them to place.
- **What you take from their file is marked as theirs**: the slide's `basis` names the
  file. List every file they brought under `brought` in the brief, with what it was used
  for, so that it is clear later what the deck rested on.

## 2. Gather

Search with `find-dev-docs` when it is available (`devdocs.py find`, `impact`, `stale`),
and open the files it names. Collect, for this meeting only:

- **What has to be asked.** Every question or proposal for these people. **A question put
  to someone is tracked in the decision register.** If the meeting needs a question that is
  not registered yet, register it first (`track-decisions`) and use its id; this is what
  makes the answer findable afterwards.
- **What they need to see to answer.** The requirement as it stands, the options with what
  each one means and changes, what cannot go on meanwhile, and the date the answer is
  needed with the reason for that date.
- **What it would touch.** For a change: the documents, tasks and code that name the
  requirement.
- **What is missing.** For new requirements: the gaps, each as a question.

Take the wording of facts from the documents. Do not improve on a requirement's statement
on the slide; if it is unclear there, that is a finding for the meeting.

**When the documents do not hold something the meeting needs, say so** to the user rather
than filling it in. It can go on a slide as an open point, with `basis` saying where it
came from (a mail, the user's account of a call).

### What stays out

The material is shown to the other side. Leave out:

- anything that is not about this meeting or these people,
- remarks about people, internal cost, price and margin, how to negotiate, anything the
  user would not say aloud in the room,
- secrets and personal data,
- your own guesses. A recommendation of yours is allowed on a question, marked as a
  proposal; it is taken from the register item, where the user has already seen it.

Tell the user, in the chat, what you left out on purpose.

## 3. Lay it out

Write the brief as JSON under `docs/local/meetings/<date of the meeting>/<short-name>.json`
and render it. `docs/local/` is private and version control ignores it (`init-dev-docs` sets that up).
Before writing there, check: in a git repository `git check-ignore docs/local/x` must report it as ignored; in a Subversion
working copy `svn status --no-ignore docs/local` must show `I`. If it does not, stop and tell the user.
The material is the user's own preparation. If it should become a shared document later,
the user moves it; do not put it elsewhere yourself.

Order the slides the way the meeting should run: what is asked first, what supports it
behind. The renderer adds the cover, an agenda of the questions, and a closing slide
listing what is asked of the other side.

```json
{
  "title": "Orders and payment: points to settle",
  "lang": "en",
  "date": "2026-12-15",
  "with": ["Customer: purchasing team"],
  "by": "Kim",
  "kind": ["decision", "problem"],
  "purpose": "Choose the payment provider and settle how long an order can be cancelled, so that the order work can start in January.",
  "brought": [ { "file": "agenda-from-kim.docx", "use": "The agenda; its three points are the three questions" } ],
  "slides": [
    { "type": "ask", "title": "Payment provider",
      "question": "Which payment provider will the shop use, and does it offer a test environment?",
      "background": ["Ordering and payment is estimated at 0.6 to 0.9 person-months; the difference is whether a test environment exists."],
      "options": [
        { "name": "A provider with a test environment", "detail": "Payment can be tried end to end before go-live.",
          "effect": "Estimate stays at the low end.", "recommended": true },
        { "name": "A provider without one", "detail": "Payment is tried with small real payments.",
          "effect": "About 0.3 person-months more." } ],
      "blocked": ["`W-5-1` Ordering and payment"],
      "needed_by": "2026-12-22",
      "refs": ["DEC-021", "REQ-ORD-001", "W-5-1"] }
  ]
}
```

Slide types:

| `type` | For | Fields |
|---|---|---|
| `ask` | One question or proposal to settle | `question`; `title` (short, for the agenda); `background` (sentences); `options` (up to three: `name`, `detail`, `effect`, `recommended`); `blocked`; `needed_by` |
| `facts` | What is agreed or built now | `title`; `items` (up to six: `text`, `ref`, `state`) |
| `change` | A requirement before and after | `title`; `before` and `after` (`text`, optional `label`); `reason`; `effects` |
| `gaps` | What is not settled | `title`; `items` (up to six: `text`, `why`) |
| `timeline` | Dates | `title`; `points` (two to six, in date order: `name`, `date`, `state` of `planned`, `fixed` or `late`, `note`) |
| `text` | Anything else, sparingly | `title`; `points` (up to six sentences) |
| `image` | A picture: a mock-up, a diagram, a page of the user's or the customer's file | `title`; `file` (a PNG, JPEG, GIF or WebP beside the brief); `caption`; `basis` (whose file it is from) |

Rules the renderer enforces:

- Every slide says where it comes from: `refs` (ids of requirements, register items,
  processes, plan tasks) or `basis` (a file or a conversation, for what the documents do
  not hold). An id that does not exist in the project is an error. `refs` takes those four
  kinds of id only; name a screen, an API or a test in `basis`.
- Every `ask` names a register item. One question per slide.
- A slide holds what fits a slide. More than three options or six items is an error; split
  it rather than shrinking it.

`state` takes the states of the documents (`agreed`, `reviewing`, `unreviewed`, `waiting`,
`built`, `partial`, `not_built`, `confirmed`, `draft`, `on_hold`, `retired`). `show_ids: false` hides the ids in
the footer when the other side should not see internal numbering; they stay in the source.

## 4. Render

```bash
python3 <skill-dir>/scripts/render_brief.py docs/local/meetings/2026-12-15/orders-and-payment.json
```

`<skill-dir>` is the folder this file is in. It writes `<name>.html`, a deck that opens in
any browser (the Present button shows it full screen; arrow keys move), and `<name>.pdf`
when a Chromium-based browser (Chrome, Edge, Chromium) is installed. Without one it says
so: the HTML then prints to PDF from the browser's print dialog, with the page size already
set. Python 3, standard library only. `--check` validates without writing.

Look at the result before handing it over: open the PDF or the page and check that no
slide runs over its edge. Then tell the user where the files are, what the slides ask, and
what you left out.

Labels exist for English, Korean and Japanese; for another language give them in a
`labels` object in the brief, using `labels/en.json` as the list of keys.

## After the meeting

This skill ends when the material is ready. What the meeting produced goes where it
belongs, with the skills that own those places:

- the meeting's notes are the evidence, like any meeting notes; requirements change from
  them with `write-requirements-spec-html`,
- answers and approvals settle their register items with `track-decisions`, the notes
  being the source,
- a question that stayed open keeps waiting, with a line of progress on its item.

The ids on the slides are what ties the answers back.

## What not to do

- Do not put anything on a slide that the documents or a named basis do not hold.
- Do not ask a question that is not in the decision register.
- Do not change a requirement, a design or a register item's outcome from this skill.
- Do not change a file the user brought unless they ask, and never without a backup made
  and confirmed first. Do not settle a difference between their file and the documents
  yourself.
- Do not write the material outside `docs/local/`, and do not commit or send it.
