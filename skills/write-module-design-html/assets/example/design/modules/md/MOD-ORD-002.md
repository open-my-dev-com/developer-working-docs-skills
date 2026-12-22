# Cancel check (MOD-ORD-002)

- Status: Confirmed
- Component: Order service (server)
- Basis: Order cancellation (REQ-ORD-002)

## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | First version. | Kim |

## 1 Overview

Answers whether an order can still be cancelled, from the order status and the payment time. It is a calculation that uses neither storage nor a clock, so the rules can be tested on their own.

| Relation | With | What for |
|---|---|---|
| Caller | Order cancellation (MOD-ORD-001) | Judge whether the order can be cancelled |

## 2 Operations

| # | Operation | Physical name | Trigger | What it does |
|---|---|---|---|---|
| 4.1 | Judge whether the order can be cancelled | `may_cancel` | On call | Answers whether the order can be cancelled |

## 3 Module variables

The module keeps no variable between two calls.

## 4 Operations in detail

### 4.1 Judge whether the order can be cancelled `may_cancel`

Called by the order cancellation module before it cancels an order. Answers whether the order can be cancelled and, if not, the reason.

- Trigger: On call
- Caller: Order cancellation (MOD-ORD-001): Cancel the order
- Basis: Order cancellation (REQ-ORD-002)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Input | Order status | `status` | `OrderStatus` | One of `PAID`, `PICKING`, `SHIPPED`, `CANCELLED`. |
| Input | Payment time | `paid_at` | `time` | The time the payment was completed. |
| Input | Judgment time | `now` | `time` | A value earlier than `paid_at` is not checked. It is judged as within the window. |
| Output | Cancel allowed | `allowed` | `boolean` | True if the order can be cancelled. |
| Output | Reason for refusal | `deny_reason` | `text` | An empty string if allowed. If refused, `state` (because of the order status) or `too_late` (because of the deadline). |
| Local | Cancel deadline | `deadline` | `time` | Found with the calculation in section 5.2. |
| Constant | Cancel window | `CANCEL_WINDOW_SECONDS` |  | 3600 seconds. The time from the payment time during which the order can be cancelled. |

#### Processing steps

- **1** Checks whether the order status is paid. If not, answers that cancelling is not possible.
    - Condition: `status != PAID`
    - **1.1** Answers not possible, with the order status as the reason. **[Ends normally]**
        - `allowed = false`<br>`deny_reason = "state"`
- **2** Calculates the cancel deadline.
    - `deadline = paid_at + CANCEL_WINDOW_SECONDS`
- **3** Checks whether the judgment time is past the deadline. If it is, answers not possible.
    - Condition: `now > deadline`
    - **3.1** Answers not possible, with the deadline as the reason. **[Ends normally]**
        - `allowed = false`<br>`deny_reason = "too_late"`
- **4** Answers allowed. **[Ends normally]**
    - `allowed = true`<br>`deny_reason = ""`

#### Guarantees

- The same three inputs always give the same answer.

#### Notes

- "When picking has not started" in the requirement is the paid status.
- The status check comes before the deadline check. If both apply, the reason is `state`.
- The same time as the deadline is within the window.

## 5 Reference

### 5.1 Constants

| Logical name | Physical name | Value | Description |
|---|---|---|---|
| Cancel window | `CANCEL_WINDOW_SECONDS` | 3600 seconds | The time from the payment time during which the order can be cancelled. (Order cancellation (REQ-ORD-002)) |

### 5.2 Calculations

#### Cancel deadline `deadline`

```
deadline = paid_at + CANCEL_WINDOW_SECONDS
```

| Logical name | Physical name | Description |
|---|---|---|
| Payment time | `paid_at` | The time the payment was completed. |
| Cancel deadline | `deadline` | The order can be cancelled up to this time, including this time. |

| Given | Result |
|---|---|
| paid_at = 10:00:00, now = 11:00:00 | deadline = 11:00:00. now equals deadline, so it is within the window. |
| paid_at = 10:00:00, now = 11:00:01 | deadline = 11:00:00. now is later than deadline, so the window has passed. |

## 6 Common to all operations

### 6.1 Exception handling

- It reads and writes nothing, so there is no failure outside the processing order.
