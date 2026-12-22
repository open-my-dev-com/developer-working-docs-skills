# API calls of a screen

Once the API design (`docs/design/api/`) has the API, the screen says how it uses it. A
screen that only names an API cannot be built: the builder must know what is sent and
what the screen does for every answer.

```json
"loads": [
  { "id": "API-ORD-020",
    "sends": [ { "to": "orderNo", "from": "The order number of the address of the screen." } ],
    "waiting": ["Areas: as for Loading"],
    "results": [
      { "on": "200", "does": "Fills the items of the Order area.", "after": ["Areas: as for the `status` received"] },
      { "on": "ORDER_NOT_FOUND", "to": "SCR-ORD-010", "message": "not_found" },
      { "on": "UNAUTHENTICATED", "message": "session" },
      { "on": "other", "message": "server", "does": "Stays.", "after": ["Areas: as for Could not load", "Loading the page again: calls the API again"] },
      { "on": "no_response", "message": "no_answer", "does": "Stays.", "after": ["Areas: as for Could not load"] } ] } ],
"actions": [
  { "key": "confirm", "label": "Cancel the order",
    "api": { "id": "API-ORD-021", "wait_seconds": 35,
             "sends": [ { "to": "reason", "from": "Item `reason`, as typed." } ],
             "waiting": ["Dialog: open", "Buttons of the dialog: disabled"],
             "results": [
               { "on": "200", "when": "`refund.status` is `DONE`", "to": "SCR-ORD-010", "message": "done" },
               { "on": "200", "when": "`refund.status` is `PENDING`", "to": "SCR-ORD-010", "message": "done_pending" },
               { "on": "ORDER_NOT_CANCELLABLE", "does": "Stays; calls API-ORD-020 again.", "message": "late",
                 "after": ["Dialog: closed", "Area Cancel: hidden"] } ] } } ],
"items": [ { "key": "member", "label": "Member", "kind": "display", "from": { "api": "API-ORD-020", "field": "memberName" } } ]
```

- `loads` are the calls made when the screen opens (or at the `when` an entry gives). An
  action that calls an API has `api`.
- `sends`: each item of the API's request with the value it gets: which item of the
  screen, which value passed on from another screen, changed how.
- `waiting`: what the screen shows and blocks while it waits, a phrase or a list with one
  part to a line. `wait_seconds`: how long it
  waits before it counts as `no_response`; without it the `wait_seconds` of `project.json`
  holds. It must not be shorter than the longest time the API design allows the API.
- `results`: one entry for each answer. `on` is a success status of the API (`200`), one
  of its error codes, `no_response` (no answer or no connection), or `other` (every error
  code not named). `when` splits one answer by a value of the body. `does` says what the
  screen does: what it shows or hides, what it loads again. It is required unless the
  result has `to` or shows a common message that says what happens; do not repeat in it
  what `after` already says. `message` is the key of the
  message shown.
- Every result also says what the screen is like afterwards, in one of three ways: `to`,
  the id of the screen it goes to; `after`, a sentence on which buttons and inputs can be
  used again, what was typed and stays, what is closed; or a `message` that is common to
  all screens and has a `then`, which already says it (the session ended, no permission,
  the server failed: name the common message and write nothing else). "Stays" alone is
  not enough: the builder must know whether the button works again.
- An item that shows a value of an answer says so in `from` (`api`, `field`).
- The renderer reads the API design and checks: the API exists; `sends` names items the
  API takes and covers the required ones; every success status, every error code (or
  `other`) and `no_response` has a result, and each result says what the screen is like
  afterwards; the waiting time is given and long enough; a `from` field is returned by the
  API, and when it has fixed codes the item covers each (through its `code_set`); the `cases` of `shows`
  cover every code. For a draft what is missing is a warning, for a confirmed screen an
  error.
- A message an answer needs and the screen lacks is added to the screen's messages, with
  the user. The API design then names that key.
- When the API is not designed yet, name it in `calls` and tell the user: the API design
  needs it. Do not invent its request or its answers here.
