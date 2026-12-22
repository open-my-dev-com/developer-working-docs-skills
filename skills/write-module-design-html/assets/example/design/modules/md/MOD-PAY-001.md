# Refund request (MOD-PAY-001)

- Status: Confirmed
- Component: Order service (server)
- Basis: Order cancellation (REQ-ORD-002)

## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | First version. | Kim |

## 1 Overview

Asks the provider for one refund and records the result in the refund record. A refund that failed, or whose request could not be sent, is requested again at regular intervals. After it has failed the set number of times, it is left in the given-up state.

| Relation | With | What for |
|---|---|---|
| Caller | Order cancellation (MOD-ORD-001) | Request one refund |
| External interface | Provider refund API (`provider_refund`) | Asks the provider to refund one payment. If it is sent again with the same duplicate-prevention key, the provider returns the first result as it was. This module measures the time spent waiting for the response, interprets the response, and decides which of the result types below it is. |
| Data used | Refund table (Refund) | Reads the refund and updates it with the result of the request. |

## 2 Operations

| # | Operation | Physical name | Trigger | What it does |
|---|---|---|---|---|
| 4.1 | Request one refund | `request` | On call | Asks the provider for one refund and records the result |
| 4.2 | Request unfinished refunds again | `retry_open` | At an interval | Finds the unfinished refunds and asks again |

## 3 Module variables

| Logical name | Physical name | Type | Description |
|---|---|---|---|
| Refunds being requested | `in_flight` | `set<text>` | The numbers of the refunds now being requested from the provider. Used so that the refund request (4.1) does not request the same refund twice at the same time. A number is added before the request and removed when it ends. There is one per process. |

## 4 Operations in detail

### 4.1 Request one refund `request`

Asks the provider for one refund once and records the result in Refund. Both right after an order cancellation and at the retry (4.2) use this function.

- Trigger: On call
- Caller: Order cancellation (MOD-ORD-001): Cancel the order

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Input | Refund number | `refund_id` | `integer` | The number of the Refund to request. |
| Input | Request time | `now` | `time` | The current time read by the caller. |
| Output | Refund state after the request | `state` | `RefundState` | One of `DONE`, `FAILED`, `GIVEN_UP`. |
| Local | Refund read | `refund` | `Refund` | The refund read by `refund_id`. May be absent. |
| Local | Provider result | `outcome` | `text` | One of the result types in section 5.5. |
| Local | Request count including this one | `tried` | `integer` | Found with the calculation in section 5.4. |
| Local | Refund state after the request | `next_state` | `RefundState` | Found with the calculation in section 5.4. |
| Module variable | Refunds being requested | `in_flight` | `set<text>` | The numbers of the refunds now being requested from the provider. Used so that the refund request (4.1) does not request the same refund twice at the same time. A number is added before the request and removed when it ends. There is one per process. |
| State value | Not yet requested | `REQUESTED` |  | Created, and no answer from the provider has been received yet. In this state the request count is 0, so one request cannot lead to giving up. |
| State value | Failed | `FAILED` |  | The last request failed. It will be requested again. |

#### Processing steps

- **1** Checks whether the same refund is being requested. Stops when it is. **[Error: Request in progress]**
    - Condition: `refund_id ∈ in_flight`
- **2** Adds the refund number to the list of refunds being requested. After this, whichever way the function ends, the number is removed just before it ends.
    - `add refund_id to in_flight`
- **3** Reads the refund.
    - `refund = the Refund read by refund_id. none if absent`
- **4** Checks whether the refund can be requested. If not, removes it from the list and stops.
    - Condition: `refund == none or refund.state ∉ {REQUESTED, FAILED}`
    - **4.1** Removes the refund number from the list of refunds being requested. **[Error: Not requestable]**
        - `remove refund_id from in_flight`
- **5** Asks the provider for the refund and gets the result type.
    - External request: `provider_refund  [Provider refund API]`
    - Sent: `idempotency_key = str(refund_id), payment_ref = refund.payment_ref, amount = refund.amount`
    - Outcome approved: `outcome = approved. provider_ref = provider_ref of the response, fail_cause = none`
    - Outcome rejected: `outcome = rejected. fail_cause = cause of the response. provider_ref keeps the value read in step 3`
    - Outcome timeout: `outcome = timeout. fail_cause = "timeout". provider_ref keeps the value read in step 3`
    - Outcome unreachable: `outcome = unreachable. fail_cause = "unreachable". provider_ref keeps the value read in step 3`
- **6** Calculates the refund state after the request.
    - `tried, next_state = the calculation in section 5.4 (refund.attempts, outcome)`
- **7** Records the result in Refund with one write. No condition is put on the update.
    - `UPDATE Refund SET state = next_state, attempts = tried, last_tried_at = now, provider_ref, fail_cause WHERE refund_id = refund_id`
- **8** Removes the refund number from the list of refunds being requested.
    - `remove refund_id from in_flight`
- **9** Returns the refund state after the request. **[Ends normally]**
    - `state = next_state`

#### Errors

| Error | Physical name | When | Result for the caller |
|---|---|---|---|
| Request in progress | `busy` | The same refund is being requested now. | Does not ask the provider. Nothing changes. |
| Not requestable | `not_requestable` | There is no Refund, or the refund state is neither not yet requested nor failed. | Does not ask the provider. Nothing changes. |

#### Notes

- The error in step 1 happens before the number is added, so the number is not removed from the list.
- In step 7, even if no row was updated, the function goes on to the next step.
- Reason for putting no condition on step 7: even if another process handled the same refund in the meantime, the provider result for the same duplicate-prevention key is the same, so overwriting is fine.

### 4.2 Request unfinished refunds again `retry_open`

Finds refunds that failed, and refunds whose request could not be sent right after creation, and requests them again. It makes refunds finish without anyone stepping in.

- Trigger: At an interval: Every `RETRY_INTERVAL_SECONDS` seconds, counted from the time the previous run ended. Runs never overlap.
- Timer starts: When the program starts, this module sets the timer. The first run is `RETRY_INTERVAL_SECONDS` seconds after that.
- Timer stops: When the program ends, the timer is stopped. If a run is in progress, it finishes the one item it is handling and does not go on to the next, and the stop waits until then. Whether to stop is checked before each item is started (including the first). After it stops, it does not start again.
- If a run fails: If a failure outside the processing order occurs in steps 1 to 2, a log is written and only that run ends. The next run goes on as usual.

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Local | Current time | `now` | `time` | Read once when the run starts. Every request of this run uses this value. |
| Local | Cutoff time | `cutoff` | `time` | Refunds requested or created before this time are the targets. |
| Local | Target refund list | `targets` | `list<Refund>` | The refunds to request again. |
| Local | Target refund | `target` | `Refund` | One item of the list. |
| Constant | Retry interval | `RETRY_INTERVAL_SECONDS` |  | 600 seconds. The run interval of the retry (4.2). The same value is also the standard for choosing what to retry (those for which this much time has passed since the last request or since creation). The refund request (4.1) does not check this interval. |
| Constant | Count per run | `RETRY_BATCH` |  | 50 items. The most items one retry run handles. |
| State value | Not yet requested | `REQUESTED` |  | Created, and no answer from the provider has been received yet. In this state the request count is 0, so one request cannot lead to giving up. |
| State value | Failed | `FAILED` |  | The last request failed. It will be requested again. |

#### Processing steps

- **1** Reads the current time and finds the cutoff time.
    - `now = system clock`<br>`cutoff = now − RETRY_INTERVAL_SECONDS`
- **2** Reads the refunds to request again. It joins into one list those in the failed state whose last request is before the cutoff time and those in the not-yet-requested state whose creation is before the cutoff time, and reads only the most items, oldest first.
    - `targets = SELECT Refund WHERE (state = FAILED AND last_tried_at <= cutoff) OR (state = REQUESTED AND created_at <= cutoff) ORDER BY (last_tried_at if FAILED, created_at if REQUESTED) ASC, refund_id ASC LIMIT RETRY_BATCH`
- **3** Requests the target refunds one at a time, in the order they were read.
    - For each: `For each target in targets, in the order read. If a failure outside the processing order occurs for one item, a log is written and it goes to the next item`
    - **3.1** Requests the refund. Does not use the state that is returned.
        - Calls: `request(refund_id = target.refund_id, now = now)  [Refund request (MOD-PAY-001): Request one refund]`
        - On error busy: `Skips this item`
        - On error not_requestable: `Skips this item`

#### Notes

- Reason for including refunds in the not-yet-requested state: so as not to miss a refund whose request right after the order cancellation could not be sent, for example because the process ended.
- The time one run spends waiting for the provider does not exceed `RETRY_BATCH` × `PROVIDER_TIMEOUT_SECONDS` seconds.

## 5 Reference

### 5.1 Data structures

#### Refund `Refund`

One refund.

Defined in: The refund table in the database design

| Logical name | Physical name | Type | Required | Rule |
|---|---|---|---|---|
| Refund number | `refund_id` | `integer` | Yes | 1 or more. Assigned by the storage. |
| Order number | `order_no` | `integer` | Yes | The order being refunded. |
| Refund amount | `amount` | `integer` | Yes | In won. 1 or more. |
| Payment transaction number | `payment_ref` | `text` | Yes | The provider transaction number of the original payment. 1 to 64 characters. |
| Refund state | `state` | `RefundState` | Yes | One of the values in section 5.2. |
| Request count | `attempts` | `integer` | Yes | The number of times the provider was asked. From 0. |
| Created time | `created_at` | `time` | Yes | The time the Refund was created. |
| Last request time | `last_tried_at` | `time` | No | None if no request has been made. |
| Provider refund number | `provider_ref` | `text` | No | Present only when the provider approved. |
| Failure cause | `fail_cause` | `text` | No | The cause of the last failure. The reason code given by the provider, or `timeout`, `unreachable`. |

### 5.2 State transitions

#### Refund state

The values of `state` of Refund. Initial state: `REQUESTED`

| Logical name | Physical name | Description |
|---|---|---|
| Not yet requested | `REQUESTED` | Created, and no answer from the provider has been received yet. In this state the request count is 0, so one request cannot lead to giving up. |
| Done | `DONE` | The provider approved. An end state. |
| Failed | `FAILED` | The last request failed. It will be requested again. |
| Given up | `GIVEN_UP` | It failed the maximum number of requests, so it is not requested any more. An end state. |

| From | To | When | Operation |
|---|---|---|---|
| Not yet requested | Done | `next_state` is done. | 4.1 Request one refund |
| Not yet requested | Failed | `next_state` is failed. | 4.1 Request one refund |
| Failed | Done | `next_state` is done. | 4.1 Request one refund |
| Failed | Failed | `next_state` is failed. | 4.1 Request one refund |
| Failed | Given up | `next_state` is given up. | 4.1 Request one refund |

### 5.3 Constants

| Logical name | Physical name | Value | Description |
|---|---|---|---|
| Provider wait time | `PROVIDER_TIMEOUT_SECONDS` | 5 seconds | The longest time to wait for the provider's answer. |
| Most requests | `MAX_ATTEMPTS` | 5 times | The most times one refund is requested from the provider. The first request is included. |
| Retry interval | `RETRY_INTERVAL_SECONDS` | 600 seconds | The run interval of the retry (4.2). The same value is also the standard for choosing what to retry (those for which this much time has passed since the last request or since creation). The refund request (4.1) does not check this interval. |
| Count per run | `RETRY_BATCH` | 50 items | The most items one retry run handles. |

### 5.4 Calculations

#### Refund state after the request `next_state`

```
tried = attempts + 1
outcome == approved                           → next_state = DONE
outcome != approved and tried <  MAX_ATTEMPTS  → next_state = FAILED
outcome != approved and tried >= MAX_ATTEMPTS  → next_state = GIVEN_UP
```

| Logical name | Physical name | Description |
|---|---|---|
| Request count | `attempts` | The value stored in Refund before the request. |
| Request count including this one | `tried` | The count including this request. It is stored as the request count of Refund. |
| Provider result | `outcome` | The result type in section 5.5. |

| Given | Result |
|---|---|
| attempts = 0, outcome = rejected | tried = 1, FAILED |
| attempts = 3, outcome = timeout | tried = 4, FAILED |
| attempts = 4, outcome = unreachable | tried = 5, GIVEN_UP |
| attempts = 4, outcome = approved | tried = 5, DONE |

### 5.5 External interfaces

#### Provider refund API `provider_refund`

Asks the provider to refund one payment. If it is sent again with the same duplicate-prevention key, the provider returns the first result as it was. This module measures the time spent waiting for the response, interprets the response, and decides which of the result types below it is.

Sent

| Logical name | Physical name | Type | Description |
|---|---|---|---|
| Duplicate-prevention key | `idempotency_key` | `text` | The refund number converted to a decimal string. |
| Payment transaction number | `payment_ref` | `text` | The payment transaction number of Refund. |
| Refund amount | `amount` | `integer` | The refund amount of Refund. |

Received

| Logical name | Physical name | Type | Description |
|---|---|---|---|
| Processing result | `result` | `text` | `approved` or `rejected`. |
| Provider refund number | `provider_ref` | `text` | Present only when approved. |
| Rejection reason code | `cause` | `text` | Present only when rejected. |

| Outcome | Physical name | When |
|---|---|---|
| Approved | `approved` | A response came, `result` is `approved`, and `provider_ref` is present. |
| Rejected | `rejected` | A response came and `result` is `rejected`. If `cause` is absent, it is treated as `unknown`. |
| Timed out | `timeout` | No response came within `PROVIDER_TIMEOUT_SECONDS` seconds after the request was sent. A response that comes at exactly that time is within the time. |
| Unreachable | `unreachable` | Every case that is none of the three above. The connection could not be made. The provider said it could not process the request. The response is not an object, or `result` is neither `approved` nor `rejected`. It is approved but `provider_ref` is absent. Any other failure happened. |

- This module does not send a failed request again on the spot. The retry (4.2) sends it again.

## 6 Common to all operations

### 6.1 Assumptions and constraints

- Checking whether a refund is in the list of refunds being requested and adding it are done in one action, so that no other call can come in between.
- When there are several processes, this list cannot stop duplicate requests between processes. In that case the provider's duplicate-prevention key stops the duplicate refund, and the record written later remains in Refund.
- A refund in the done or given-up state is not requested again.

### 6.2 Exception handling

- If the Refund cannot be read in the refund request (4.1), that failure is passed to the caller.
- If the Refund cannot be updated after the provider answered in the refund request (4.1), a log is written and that failure is passed to the caller. Refund stays in its previous state, so the next retry run requests again with the same key and the provider returns the first result.
- In either case, the refund number is removed from the list of refunds being requested.
