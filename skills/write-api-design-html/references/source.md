# The source files of the API design

What each file under `docs/design/api/source/` holds, field by field. Read this before you write or change one of them; `SKILL.md` says when.

## Contents

- project.json
- common.json
- externals.json
- apis/API-ORD-021.json

## project.json

`title`, `lang`, `summary`, `version` (of the API, for the OpenAPI file), `status` (`draft`,
or `confirmed` with `confirmed_by` and `confirmed_on` once every API is confirmed),
`history` (changes of the common rules and the external dependencies only; see "History"
below), `skipped` (`[{"screen": "SCR-ORD-030", "action": "recalc", "reason": "...",
"by": "Lee", "on": "2026-12-10"}]`), and `screens_root`, `database_root`, `codes_root`,
`environment_root`, `operation_root`, `requirements_root`, `decisions_root` only when not
under `docs/`.

## common.json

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

## externals.json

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

## apis/API-ORD-021.json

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
