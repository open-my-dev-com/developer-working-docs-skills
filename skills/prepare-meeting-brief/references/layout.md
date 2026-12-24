# Step 3: lay it out

What the brief holds and how its source is written. Read it before you write or change a brief.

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
