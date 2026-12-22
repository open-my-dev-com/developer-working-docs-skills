---
name: write-api-design-html
description: Writes the API design of a system together with the user, under docs/design/api/. One document per API, complete enough to build from. Each has how it is called (method and path over HTTP, or the name of a message, procedure, function or command), who may call it, the request (headers, path variables, query, body, a real example), the responses (success body, every error with status, code and message, examples), the processing as a flow diagram followed by the detail of each step (checks, database access with its condition, columns, values and expected rows, transactions, external calls with time limit and retry), what is logged and how to search it. Common rules are written once. Renders a list, HTML, Markdown and an OpenAPI file. Use for an API design or specification, endpoint design, messages or calls between programs, request and response definitions, backend processing design, error codes, or when a screen needs an API that is not designed yet. Use after screens and tables exist.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# API design

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

The API design says, for each API of the system, what it receives, how it processes it and
what it returns, precisely enough that somebody builds it without asking. Two people read
it: the one who builds the API, and the one who builds the screen that calls it.

A list of fields is not a design. A design also says in which order things are done, where
the flow ends early and with which answer, which rows are read by which condition, what is
written in which transaction, what happens when an outside system does not answer, and what
is logged so that it can be found later.

## What counts as an API here

Anything one program calls in another and gets an answer from: an HTTP endpoint, a message
over a socket, a remote procedure, a function of a library that others build on, a command.
They have the same parts (what goes in, what comes back, what can fail, what is done in
which order), and this document is written the same way for all of them. Two things differ:

- **How it is called.** Over HTTP: `method` and `path`. Otherwise: `"transport"` (one
  lower-case word: `grpc`, `socket`, `function`, `command`, or the project's own) and
  `"call"`, the name the caller writes. `"transport"` in `common.json` sets it for every
  API of the project; an API can still give its own.
- **How an outcome is named.** Over HTTP `status` is the number. Otherwise it is the name
  or number that transport uses (`OK`, `NOT_FOUND`, an exit code). Use the same names in
  `responses`, in the exits of the flow, and in the errors.

Headers, path variables and query belong to HTTP and are left out elsewhere; what is
passed goes into `request.body.items`. The OpenAPI file holds the HTTP APIs only. An
external call that is not HTTP gives `"call": { "name": ..., "via": ... }` in place of
`method` and `path`.

## Five rules

1. **The user decides which APIs exist.** Suggest from the screen design (`--suggest`), as
   questions. An API you only thought of is a candidate until the user takes it up.
2. **One API at a time, with the user.** Write a draft through questions, show it, correct
   it, and have the user confirm it. Do not write ten APIs ahead of the conversation.
3. **The flow comes first; the details follow from it.** Write the steps in order and where
   each can end. Then say, for each step, exactly what it does. An error that no step
   returns, or a step whose failure has no answer, is a hole.
4. **Every value is named.** A database access gives its condition, its columns, the value
   written to each, and how many rows are expected and what is done otherwise. An external
   call gives its time limit and its retry. A log gives its event name and its fields.
5. **Nothing from memory about the outside.** A field, a limit or a rule of an external
   system comes from its document or its answer; say which. What nobody has said is a
   decision in the register.

## What it rests on

- **The screen design** (`docs/design/screens/`): an API names the screen and the action
  that call it. Messages shown on an error are the messages of the screen design.
- **The database design** (`docs/design/database/`): tables and columns are named as they
  are there. A table or a column the API needs and the database design lacks is a finding:
  tell the user, and do not confirm the API before the database design has it.
- **The code definitions** (`docs/design/codes/`): a request or response item whose value
  is one of a closed list points to its code set with `code_set` and the renderer fills the
  codes in. The list is not written again here.
- **The environment design** and **the operation scenarios**, when they exist: the
  environments of an external dependency; `S-06` in a text becomes a link.
- **The requirements** and **the decision register**.

None is required to start. What is missing is not checked.

## Order of work

1. **Common rules** (`common.json`), once, before the first API: base path, names, value
   formats, authentication, the headers of every request and response, the error format
   and the errors any API can return, the log format and its common fields. Ask; recommend
   where you have a reason. See `references/questions.md`.
2. **Which APIs.** `--suggest` lists the actions of the screen design that do something
   and that no API is called from. Offer them one at a time, or a few of one kind together
   when the same answer plainly fits them all. For each the user says:
   write it now, keep it as a candidate, or no API is needed (`skipped` in `project.json`).
3. **One API**: basics, request, responses, then the flow, then each step. The part "One
   API" of `references/questions.md` lists what to ask. Show the
   rendered document. The user confirms.
4. **External dependencies** (`externals.json`) when the first API calls one.

## What nobody has answered yet

Do not invent an answer, and do not write a placeholder such as "to be decided".

1. Register the question with `track-decisions` (a file under
   `docs/decisions/source/waiting/`, with `raised.doc` `api` and `raised.where` naming
   the API and the place).
2. Put `"decisions": ["DEC-043"]` on the thing the question is about: the API, `auth`,
   `request`, `responses`, one item of the request or the response, one error, one step,
   one entry of `db`, one log. The document shows the question at that place.
3. Leave the undecided value out: no `enum` yet, no `message` yet, no `rows` case yet. An
   item that waits for a decision may be left out of the example.
4. An API with a question that waits cannot be confirmed; `--todo` lists it.

When the user is not there to answer (they left answers beforehand, or the session runs
unattended): write what was answered, register the rest as above, render, and stop
before confirmation. Tell the user the open questions first when they return.

## The states of an API

| `status` | Meaning | What it needs |
|---|---|---|
| `candidate` | Raised, not taken up yet | A title; `raised` (by, on, why) helps |
| `draft` | Being written | Anything; the document lists what is still missing |
| `confirmed` | The user confirmed it | Everything below, `confirmed_by`, `confirmed_on`, and no open decision |

Only the user confirms. `--todo` lists what each draft still lacks.

## The source

`docs/design/api/source/`. Only the source is edited.

### project.json

`title`, `lang`, `summary`, `version` (of the API, for the OpenAPI file), `status` (`draft`,
or `confirmed` with `confirmed_by` and `confirmed_on` once every API is confirmed),
`history` (changes of the common rules and the external dependencies only; see "History"
below), `skipped` (`[{"screen": "SCR-ORD-030", "action": "recalc", "reason": "...",
"by": "Lee", "on": "2026-12-10"}]`), and `screens_root`, `database_root`, `codes_root`,
`environment_root`, `operation_root`, `requirements_root`, `decisions_root` only when not
under `docs/`.

### common.json

```json
{
  "base": { "path": "/api/v1", "request_type": "application/json", "response_type": "application/json",
            "error_type": "application/problem+json" },
  "security_scheme": { "type": "http", "scheme": "bearer", "bearerFormat": "JWT" },
  "auth": { "token": "A JWT signed with RS256, issued by the login API.",
            "verify": ["The signature is checked with the public key read from `AUTH_JWKS_URL`.", "`exp` is later than now."],
            "unavailable": ["When the keys cannot be read and none is cached: `500 INTERNAL_ERROR`."],
            "claims": [ { "name": "sub", "means": "The staff id." }, { "name": "roles", "means": "An array of role names." } ],
            "failures": [ { "when": "No header, bad signature, expired", "code": "UNAUTHENTICATED" } ] },
  "rules": [ { "title": "Names", "text": ["Paths use plural nouns in lower case.", "Items of a body are in camelCase."] } ],
  "headers": {
    "request": [ { "name": "Authorization", "required": true, "auth_only": true, "value": "`Bearer <access token>`", "example": "Bearer eyJ...(shortened)" },
                 { "name": "X-Request-Id", "required": false, "value": "UUID", "example": "6f1c2a9e-...", "note": "Made by the server when absent." } ],
    "response": [ { "name": "X-Request-Id", "required": true, "value": "UUID", "example": "6f1c2a9e-..." } ] },
  "errors": {
    "format": ["An error body follows RFC 9457 with one more member, `code`."],
    "items": [ { "name": "code", "type": "string", "always": true, "note": "The error code of the tables of each API." } ],
    "codes": [ { "status": 401, "code": "UNAUTHENTICATED", "title": "Login is required", "when": "No token, or it has expired.", "message": "Common screen message `session`.", "retry": "After login" } ] },
  "logs": {
    "format": ["One JSON object per line."],
    "fields": [ { "name": "event", "type": "string", "from": "always", "note": "The name given in the log table of the API." } ],
    "levels": [ { "level": "ERROR", "when": "Something failed for good and a person must look at it." } ],
    "events": [ { "event": "request.refused", "level": "WARN", "when": "A request ends with `400`, `401`, `403` or `404`.",
                  "fields": [ { "name": "code", "from": "the error code returned" } ] } ],
    "never": "Names, phone numbers, addresses, tokens, keys." }
}
```

- Headers of `headers.request` are shown in every API; one with `auth_only` is left out of
  APIs that need no authentication.
- `errors.codes` are the errors the system handles in one place for every API. An exit
  of a flow names one by its code; an API does not list them again.
- `auth` is needed as soon as one API requires authentication: what the token is, how it
  is verified step by step, which member carries the user and which the roles, which
  failure gives which error, and what happens when it cannot be verified at all
  (`unavailable`: keys that cannot be read, caching, a member that is missing).
- Where a stored type and a sent type differ (an amount with decimals sent as an integer,
  a time with fractions sent in seconds), a rule says how one becomes the other and what
  happens to a value that does not fit. It also says which clock "now" is.
- `logs.events` are events any API can write (a refused request, an unexpected failure).
  An exit of a flow names one of them or an event of its own API.
- An error has a `title`, the short sentence of the error body. Say in `errors.format`
  how `type` is made from the code.
- `security_scheme` goes into the OpenAPI file as it is.

### externals.json

A system outside this one that an API calls. What is agreed with it is written here once;
a step of a flow names it by its key.

```json
{ "externals": [ { "key": "payment", "name": "Payment provider", "what": "Refunds a card payment.",
    "spec": { "where": "The provider's API document, chapter 4", "version": "edition 2.3" },
    "auth": "Merchant key in the header `X-Merchant-Key`.", "kept": "Secrets Manager, `shop/<environment>/payment-merchant-key`.",
    "retry": "Allowed after a time limit or `5xx`, with the same `Idempotency-Key`. Never after `4xx`.",
    "duplicate": "The same `Idempotency-Key` returns the first result.", "limit": "...", "contact": "...",
    "settings": [ { "name": "PAYMENT_BASE_URL", "holds": "The address of the provider for the environment." },
                  { "name": "PAYMENT_MERCHANT_KEY", "holds": "The merchant key as plain text, read from the secret at start." } ],
    "environments": [ { "env": "dev", "none": "The stub `tools/payment-stub`." }, { "env": "stg", "where": "`https://sandbox.pay.example/v2`" } ] } ] }
```

`settings` names the settings of the application that hold the address and the
credential, and `environments` gives the address for every environment, a stub included.
`kept` says where the credential is, never the credential. The other system's own
document stays the reference for its fields; the step that calls it says which operation
is called, with which of our values, and what is read from the answer.

### apis/API-ORD-021.json

The whole of one API. `assets/example/design/api/source/apis/API-ORD-021.json` is a
complete one; read it before writing the first.

**Basics**

```json
{ "id": "API-ORD-021", "status": "draft", "group": "Orders", "operation": "cancelOrder",
  "title": "Cancel an order", "method": "POST", "path": "/orders/{orderNo}/cancellation",
  "does": "Cancels a paid order that is not being picked yet, and asks the payment provider to refund it.",
  "called_from": [ { "screen": "SCR-ORD-020", "action": "cancel" } ],
  "auth": { "required": true, "roles": ["staff"], "scope": "..." },
  "repeat": "An order that is already cancelled is answered with what is stored. Nothing is refunded twice.",
  "response_time": { "usual": "Usually under 2 seconds.", "max_seconds": 30 },
  "requirements": ["REQ-ORD-002"] }
```

`path` is written without the base path.

- `called_from`: the screen and its action. A call made when the screen opens has no
  action: `{"screen": "SCR-ORD-020", "note": "when the screen opens"}`. `called_by` in
  words replaces it when no screen calls the API (a batch, another system).
- `auth.roles` are the roles that may call it; `auth.scope` says in words on which
  records they may act ("only orders of the own warehouse"); `auth.who` says who the
  caller is when it is not a logged-in user.
- `history`: the first entry of an API has the kind `new`, also when a thin draft
  existed before. `repeat` says what happens when the same
request is sent twice, also when two arrive at the same moment: every API that writes
answers it, as plain facts (what is returned, what is not done twice), without words
such as "safe". `response_time.max_seconds` is the longest the API may take. The renderer adds
up the worst case of the external calls and refuses a maximum they can exceed.

**Request**

```json
"request": {
  "headers": [],
  "path":  [ { "name": "orderNo", "type": "integer", "required": true, "rule": "The order number, 1 or more.", "example": 10042 } ],
  "query": [],
  "body":  { "items": [ { "name": "reason", "type": "string", "required": true,
                          "rule": "1 to 200 characters after blanks at both ends are removed.", "example": "The member asked by phone" } ] },
  "example": { "path": "/api/v1/orders/10042/cancellation", "body": { "reason": "The member asked by phone" } } }
```

- `type`: `string`, `integer`, `number`, `boolean`, `date`, `datetime`, `object`, `array`,
  `file`. A nested item is named by its path: `refund.status`, `lines[].quantity`.
- `rule` says what is accepted, in words a builder can test: what counts as a character,
  which blanks are removed, which check comes first. `enum`, `min_length`, `max_length`,
  `minimum`, `maximum`, `pattern` also go into the OpenAPI file; give them only when they
  hold for the value exactly as it is sent.
- **A value from a closed list of the business** (a status, a type, a reason that is stored
  or shown) is `"code_set": "order_status"`, a set of the code definitions
  (`write-code-definitions-html`), with no `enum`: the codes come from the set. A request
  item takes the values in use; a response item can also give retired ones, since stored
  data still has them. When this API takes or gives only some codes of the set, add `enum`
  with exactly those (`"code_set": "order_status", "enum": ["CANCELLED"]`); a code the set
  does not have is refused. The API exchanges the `code` of a value. Where the set gives a
  `stored` value (an existing database kept as it is), that is what steps reading or writing
  the database use, and the step says so. An `enum` without `code_set` is for values that belong to the interface alone (a sort
  order, a format); the renderer refuses one that repeats values of a code set. If the set
  is missing, write it first, and render the code definitions again after pointing to it.
- An empty list is written as `[]`; no body is `"body": {"none": "A GET has no body."}`.
- An API without a body still has an example when its path has variables:
  `"example": {"path": "/api/v1/orders/10042"}`.
- `example.body` is a request as it is really sent. The renderer puts the method, the
  path and the headers around it. Values are invented; never real personal data, and a
  token is shortened.

**Responses**

```json
"responses": {
  "success": [ { "status": 200, "when": "The order is cancelled, by this request or by an earlier one." } ],
  "body": { "items": [ { "name": "refund.status", "type": "string", "always": true, "enum": ["DONE", "PENDING"],
                         "note": "`DONE`: refunded. `PENDING`: not refunded yet.", "example": "DONE",
                         "from": "Cancelled now: `DONE` when step 9 wrote `D`. Already cancelled: from `refunds.status` read in step 4." } ] },
  "example": { "status": 200, "body": { "orderNo": 10042, "status": "CANCELLED", "refund": { "status": "DONE", "amount": 12800 } } },
  "errors": [ { "status": 409, "code": "ORDER_NOT_CANCELLABLE", "when": "Picking has started or the order is shipped.",
                "title": "The order can no longer be cancelled", "message": "Screen message `late`.", "retry": "No" } ],
  "error_example": { "status": 409, "body": { "type": "...", "title": "...", "status": 409, "code": "ORDER_NOT_CANCELLABLE", "instance": "..." } } }
```

- `when` of an error is the situation; `title` is the sentence of the error body;
  `message` is what the user sees: the key of the message in the screen design when it
  has one, otherwise the text the user gives. When nobody has given a text, it is an open
  question on that error. `retry` says whether sending again can help. Tell the user in
  the conversation that the screen design lacks the message; do not write that into this
  design.
- An error code two APIs send is written in both, with the same status and title.
- Every item of the success body says where its value comes from (`from`): which step
  read or made it, on each way the API can succeed. An API that can answer `200` from
  three places gives the source for all three.
- `errors` holds the errors particular to this API. An error of the common rules that a
  step of this API returns (not logged in, no permission, an unexpected failure the
  processing catches) is added to the table by the renderer, marked as common: whatever
  the processing sends is in the table.
- An error that arises outside the processing (an unknown path, something in front of the
  API) is not listed per API. It belongs in the common rules, and only when the system
  really handles it in one place.

**Flow**

The steps from top to bottom. A step can end the request early (`exits`); otherwise the
next step follows. The last step has the kind `end`.

```json
"flow": [
  { "id": "3", "kind": "step", "title": "Read the order",
    "db": [ { "table": "orders", "op": "select", "columns": ["order_no", "status", "cancelled_at"],
              "where": ["`order_no = :orderNo`", "`deleted_at IS NULL`"], "lock": "None. The state is checked again in step 7.",
              "rows": { "zero": "`404 ORDER_NOT_FOUND`.", "one": "Go on." } } ],
    "exits": [ { "when": "0 rows", "error": "ORDER_NOT_FOUND", "log": "request.refused" } ] },
  { "id": "4", "kind": "ask", "title": "Already cancelled?", "next": "No",
    "decide": "`status` read in step 3 is `C`.", "yes": "Return `200` with the stored values. Nothing is written.",
    "exits": [ { "when": "Yes", "status": 200, "text": "the stored values", "log": false } ] },
  { "id": "7", "kind": "step", "tx": "A", "title": "Cancel the order and record the refund request",
    "db": [ { "table": "orders", "op": "update", "where": ["`order_no = :orderNo`", "`status = 'P'`"],
              "set": [ { "column": "status", "value": "`'C'`" }, { "column": "cancelled_at", "value": "the current time" } ],
              "rows": { "zero": "Picking started in between. Roll back and return `409 ORDER_NOT_CANCELLABLE`." } } ],
    "exits": [ { "when": "0 rows updated", "error": "ORDER_NOT_CANCELLABLE", "log": "order.cancel_refused" } ] },
  { "id": "8", "kind": "external", "external": "payment", "title": "Ask the provider for the refund",
    "call": { "method": "POST", "path": "/refunds", "note": "Provider document 4.1.",
              "headers": [ { "name": "Idempotency-Key", "value": "`refund_id` of step 7. The same value on every attempt." } ],
              "body": [ { "name": "payment_id", "value": "`provider_payment_id` of step 5." }, { "name": "amount", "value": "`amount` of step 5." } ] },
    "limits": { "connect": 3, "read": 10, "attempts": 2, "waits": [2] },
    "success": ["HTTP `200`, the body is JSON, and its `status` is `REFUNDED`."],
    "reads": [ { "name": "refund_id", "use": "Written to `refunds.provider_refund_id` in step 9." } ],
    "outcomes": [ { "when": "`200` and `status` `REFUNDED`", "retry": "No", "then": "Success. Go to step 9." },
                  { "when": "No answer within the time limits", "retry": "Yes", "then": "After the last attempt: failure with reason `timeout`." },
                  { "when": "`4xx`", "retry": "No", "then": "Failure with reason `rejected`." },
                  { "else": true, "retry": "No", "then": "Failure with reason `unconfirmed`." } ],
    "logs": "`refund.call` for every attempt." },
  { "id": "10", "kind": "end", "status": 200, "title": "Return 200", "returns": "The success body." } ]
```

- `kind`: `step` (something done inside the system), `ask` (a branch), `external` (a call
  to an external dependency), `end`.
- `exits`: each has `when` and ends with `error` (a code of the API's errors), `status` (a
  success status, with `text`) or `text`. A branch has `next`, the answer that goes on.
  Each exit also has `log`: the event written there, or `false` when none is.
- A step says what it does with the entries it needs, each a text or a list: `checks`,
  `does`, `rule`, `decide`, `yes`, `no`, `sends`, `timeout`, `retry`, `returns`, `logs`,
  `fails`, `note`.
- **A step that hands the work to a module** names the module by its id in the step
  (`MOD-ORD-001`), when the project has a module design. What that module does is written
  there once, with its own cases; the flow of the API keeps what belongs to the call
  itself (who may call, what is checked of the request, which answer each outcome of the
  module becomes). The module design warns when an API and a module do not name each other.
- **An external call** is a contract of its own:
  - `call`: the method and path of the other system, and each header and body item we
    send with the value it gets and where that value comes from;
  - `limits`: seconds to `connect` and to `read`, the number of `attempts`, and the
    `waits` between them, as numbers. The document shows the worst case;
  - `success`: exactly what counts as success (status and what the body must say);
  - `reads`: what is read from the answer and what it is used for;
  - `outcomes`: for each result (success, no answer, `5xx`, `4xx`, a call that could not
    be sent), whether it is tried again and what is done. The last entry has
    `"else": true`: every result no other entry names, so that the table is closed.
- `tx` names the transaction a step belongs to. Steps with the same letter are one
  transaction. An external call is not inside one unless the design says why.
- **`db`**, one entry for each access:
  - `table` and `op` (`select`, `insert`, `update`, `delete`);
  - `where`: the condition that picks the rows, each part on its own line, with
    `:name` for a value of the request or of an earlier step;
  - `columns` for a select; `set` for an insert or update, each column with the value
    written to it and where that value comes from;
  - `rows`: what is done for the row counts that can occur: 0 rows (`zero`), 1 (`one`),
    2 or more (`many`). A row that is always there (it is guaranteed by a foreign key)
    is `{"always_one": "foreign key `fk_orders_member`"}`. Write a case when it happens or could happen, however rarely.
    Leave out a case a constraint of the database design rules out (a second row for a
    primary key): a design does not list what cannot be. When nothing rules out several
    rows, `many` says which one is taken;
  - `order`, `limit`, `lock` where they matter.
- The flow is a line with exits, not a graph. When two long paths differ from the start,
  they are two APIs, or one step whose detail says what differs.

The renderer checks the flow against the responses: every error of the API is returned by
some step, every exit names an error the API has, every success status is reached.

**Data, logs, notes**

```json
"db_rules": [ { "table": "orders", "column": "cancelled_at", "how": "Step 6: refused after 3,600 seconds from `payments.paid_at`." } ],
"data_note": ["`refunds` allows one row with status `R` per order (partial unique index of the database design)."],
"logs": [ { "event": "refund.failed", "step": "8", "level": "ERROR", "when": "The call failed for good.",
            "fields": [ { "name": "order_no", "from": "`orderNo` of the path" }, { "name": "reason", "values": ["timeout", "http_5xx", "rejected"] } ] } ],
"log_examples": [ { "time": "...", "level": "ERROR", "event": "refund.failed", "request_id": "...", "order_no": 10042, "reason": "timeout" } ],
"searches": [ { "want": "Refunds that somebody must send again", "condition": "`event = refund.failed`" } ],
"notes": ["A failed refund is not sent again automatically; operations send it again by hand."]
```

- The data section of the document is gathered from the `db` of the steps; it is not
  written twice. An API that touches no table has `"data": {"none": "reason"}`.
- `db_rules`: the database design puts rules on some columns ("cancellation is possible
  within 1 hour of payment"). In an API that writes to the database, for every such
  column it reads or writes, the document lists the rule, and the API says how it keeps it (`how`) or why it does not apply
  (`na`). A rule nobody answered keeps the API from being confirmed.
- A log has a fixed `event` name, the step that writes it, a level, when exactly, and its
  fields beside the common ones. Each field says where its value comes from (`from`) or
  lists its closed set of values (`values`). A field is only logged at a step that has
  the value. An API with no event of its own has `"logs": {"none": "reason"}`; the common
  events its exits write are listed by the renderer.
- `log_examples` are lines as they are really written. `searches` say what somebody will
  want to find later and by which fields: write them with the person who will operate it.
  The query syntax of the log tool is not written here unless the tool is decided.
- `notes`: anything else a builder or an operator must know and that has no place
  above, stated as facts. Optional; most APIs need none. What a step must do is written
  in the step, and what another design lacks is not written here.

## History

Each API keeps its own `history`; `project.json` keeps that of the common parts. The list
shows all of them together, so nothing is written twice.

```json
"history": [
  { "date": "2026-12-09", "by": "Kim", "kind": "new", "changes": ["First version."] },
  { "date": "2026-12-10", "by": "Kim", "kind": "change", "changes": [
      "Step 6: refuses after one hour from payment; error `CANCEL_PERIOD_OVER` added.",
      "Step 8: attempts reduced from 3 to 2." ] } ]
```

- `kind` is `new` or `change`. `changes` lists what changed, one thing per entry, naming
  the step, the item or the error: a reader of the old version must find what to redo.
- The first entry gives "written by" in the document, the last one "last changed by".
  `confirmed_by` and `confirmed_on` say who confirmed the API as final, and when: that is
  the user, not the writer.
- What another design still needs (a column, a screen message) is not written into this
  design, neither as history nor as a note. The renderer reports a missing table or
  column itself; anything else is told to the user in the conversation.
- In the document the history is folded and stands above the basics, newest first.

## Render

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/api              # the list, the common rules and one document per written API
python3 <skill-dir>/scripts/render_spec.py docs/design/api --check      # validate only
python3 <skill-dir>/scripts/render_spec.py docs/design/api --suggest    # actions of the screen design no API is called from yet
python3 <skill-dir>/scripts/render_spec.py docs/design/api --todo       # what each draft still lacks
python3 <skill-dir>/scripts/render_spec.py docs/design/api --openapi    # also write openapi.json
python3 <skill-dir>/scripts/render_spec.py docs/design/api --next-id ORD
```

Python 3, standard library only. It writes:

- `api.html`, `api.md`: the API list by group with states, the common rules, the external
  dependencies, open decisions and what has not been talked about.
- `detail/API-ORD-021/API-ORD-021.html`, `.md`: one self-contained document per draft or
  confirmed API. The HTML draws the flow; the Markdown carries it as a Mermaid diagram and
  as a table.
- `openapi.json` with `--openapi`: an OpenAPI 3.1 description of the drafts and the
  confirmed APIs, made from the same source. The design is the source; the file is
  generated and never edited. Validate it with the project's own OpenAPI tool before it is
  given to anybody.

It refuses a confirmed API that lacks something, a maximum response time the external
calls can exceed, an example that does not match the items,
a path variable that is not described, an exit to an error the API does not have, a pointer
to a screen, a step or an external dependency that does not exist, a secret written out,
and a paragraph over 300 characters.

## Written to be read

- The HTML is designed to be read on a screen: the endpoint and the purpose at the top,
  key facts as cards, a flow diagram, step cards. It is not the Markdown with borders;
  do not judge a source by how it would read as plain text.
- One statement per entry; particulars one by one.
- Values are exact: the status, the code, the column, the number of seconds.
- Say a thing once. The retry of an external system is in `externals.json`; a step repeats
  it only where it differs.
- No sentence that would be true of any API.
- A cell is a fact, not a story: "Cancelled. An order already cancelled gets the same
  answer.", not an account of how it came about.
- An id of another document is never left alone. The renderer writes the name with the id
  in brackets, "Order detail (SCR-ORD-020)", for a screen, an API, a requirement or a
  register item, in running text as well. Write only the id in the source.

## When something changes

- **An API gains an answer** (a new error code, a new value of an item): the screens
  that call it must say what they do for it. Render the screen design; it lists the
  calls that no longer cover every answer.
- **A screen changes**: `--suggest` lists new actions. An API whose caller changed goes
  back to `draft`, is changed with the user, and is confirmed again.
- **A table changes**: the renderer reports columns that no longer exist.
- **A requirement changes**: find where it is met (`devdocs.py impact REQ-...` of
  `find-dev-docs`), then as above.
- **Whenever an API is confirmed**, the first time too, run `devdocs.py seen api` when
  `find-dev-docs` is available: it records which state of each requirement the APIs were
  confirmed against, so that a later change of a requirement shows up.
- **After it is built**: when the code had to differ from the design, change the design
  with the user; do not leave the two apart.

Record changes in `history`.

## When the customer has its own format

Write the APIs first; they stay the source. Then follow `adopt-company-format` (kind
`api`). An API list and an item sheet per API in a spreadsheet are the common case.

## Language

Write the source in the language the user works in. Labels exist for `en`, `ko`, `ja`.
Paths, item names, codes, events, table and column names stay as they are.

One document, one language. Everything a person reads is in the language of
`project.json` (`lang`); ids, keys, codes, names of products and technologies, and names
in code or in the database stay as they are. Material in another language is taken over in
the document's language, not pasted.

The renderer warns about text that is probably in another language (letters of another
script, a sentence with no letter of the document's language). It cannot judge wording. A name that stays as it is written (a product, a brand, a term of the customer) is listed under `keep_as_written` in `project.json`, and the warning leaves it alone.
So after writing or changing the document, read the rendered result once only for
language, apart from checking the content: mixed languages, a term written two ways, a
sentence translated word for word. Where the tool can start a separate agent, give this
reading to one that did not write the document, with the rendered Markdown and the
language; correct what it reports in the source and render again. In Claude Code the
plugin brings this reader as the agent `dev-docs:language-reviewer`.

Before the user confirms a design, have it read by someone who has to build from it and
did not write it: what blocks them, what they would have to guess, where two documents
disagree. In Claude Code the plugin brings this reader as the agent
`dev-docs:build-reviewer`; elsewhere start a separate agent with that task. Settle what it
reports with the user before the status becomes `confirmed`.

## What not to do

- Do not decide for the user which APIs exist, and do not write APIs to cover every screen.
- Do not confirm an API yourself.
- Do not write a step without saying what happens when it fails.
- Do not write an external call without its request, its success test and what is done
  for each result.
- Do not write a database access without its condition and what is done for each row
  count that can occur. Do not list cases that cannot occur.
- Do not leave anything to be guessed that the design can state. What truly cannot be
  known yet is a decision in the register, not a gap in the document.
- Do not invent a table, a column, a screen message or a rule of an external system. What
  is missing in another design is a finding for that design.
- Do not invent a time limit, a retry or a limit. Recommend one with your reason and let
  the user decide, or register a decision.
- Do not write a secret, a real token, or real personal data in an example.
- Do not edit the generated OpenAPI file.
- Do not commit or push; that is the user's.
