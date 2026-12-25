# Order cancellation (MOD-ORD-001)

- Status: Confirmed
- Component: Order service (server)
- Basis: Order cancellation (REQ-ORD-002)

## History

| Date | Change | By |
|---|---|---|
| 2026-12-18 | First version. | Kim |

## 1 Overview

Changes one order with a cancel request to the cancelled state, creates the refund record for that order, and sends out the refund request. Judging whether the order can be cancelled is left to the cancel-check module, and talking to the provider is left to the refund request module.

| Relation | With | What for |
|---|---|---|
| Caller | API-ORD-021 | Cancel the order |
| Called module | Cancel check (MOD-ORD-002) | Has it judge whether the order can be cancelled. |
| Called module | Refund request (MOD-PAY-001) | Asks the provider for the refund. That module also retries failed refunds. |
| Data used | Order table (Order) | Reads the order and updates it to the cancelled state. |
| Data used | Refund table (Refund) | Creates the refund record and reads the refund state of an order that is already cancelled. |

## 2 Operations

| # | Operation | Physical name | Trigger | What it does |
|---|---|---|---|---|
| 4.1 | Cancel the order | `cancel` | On call | Cancels the order and sends out the refund request |

## 3 Module variables

The module keeps no variable between two calls.

## 4 Operations in detail

### 4.1 Cancel the order `cancel`

Called by the API that received the buyer's cancel request. When the order is cancelled, it also sends out the refund request.

- Trigger: On call
- Caller: API-ORD-021
- Basis: Order cancellation (REQ-ORD-002)

#### Inputs, outputs and names

| Kind | Logical name | Physical name | Type | Description |
|---|---|---|---|---|
| Input | Order number | `order_no` | `integer` | The order to cancel. The caller guarantees that it is a number of 1 or more. |
| Input | Cancel reason | `reason` | `text` | The caller guarantees that the length after removing leading and trailing whitespace is from 1 to `REASON_MAX` characters. |
| Input | Request time | `now` | `time` | The caller reads it once and passes it. Every step uses this value. |
| Output | Cancel time | `cancelled_at` | `time` | The cancel time recorded on the order. |
| Output | Refund progress | `refund_state` | `text` | The value the caller uses to decide whether to show the buyer refund completed or refund in progress. `DONE`: the provider approved. `PENDING`: not approved yet (this includes not yet requested, waiting for a retry, and given up). |
| Local | Order read | `order` | `Order` | The order read by `order_no`. May be absent. |
| Local | Refund read | `refund` | `Refund` | The refund of an order that is already cancelled. |
| Local | Cancel allowed | `allowed` | `boolean` | The result of the judgment. |
| Local | Reason for refusal | `why_not` | `text` | The reason given by the judgment. `state` or `too_late`. |
| Local | New refund number | `new_refund_id` | `integer` | The number of the Refund created in step 6.3. |
| State value | Paid | `PAID` |  | Payment is done and picking has not started. |
| State value | Cancelled | `CANCELLED` |  | The order has been cancelled. |

#### Processing steps

- **1** Reads the order.
    - `order = the Order read by order_no. none if absent`
- **2** Checks whether the order exists. Stops when it does not. **[Error: Order not found]**
    - Condition: `order == none`
- **3** If the order is already cancelled, returns the stored result and ends. Writes nothing and does not request a refund.
    - Condition: `order.status == CANCELLED`
    - **3.1** Reads the refund of that order.
        - `refund = the Refund read by order_no (exactly one)`
    - **3.2** Returns the stored cancel time and refund progress. **[Ends normally]**
        - `cancelled_at = order.cancelled_at`<br>`refund_state = (refund.state == DONE) ? DONE : PENDING`
- **4** Has the module judge whether the order can be cancelled.
    - Calls: `MOD-ORD-002.may_cancel(status = order.status, paid_at = order.paid_at, now = now)  [Cancel check (MOD-ORD-002): Judge whether the order can be cancelled]`
    - Use of the result: `allowed = the returned allowed; why_not = the returned deny_reason`
    - Basis: Order cancellation (REQ-ORD-002)
- **5** Stops when the judgment is a refusal. **[Error: Cancel not allowed]**
    - Condition: `allowed == false`
- **6** Does the order update and the refund creation in one transaction.
    - All or nothing: `One transaction. If it stops inside, everything written inside is rolled back`
    - **6.1** Updates the order to the cancelled state. The update happens only if the order status is still paid.
        - `UPDATE Order SET status = CANCELLED, cancelled_at = now, cancel_reason = trim(reason) WHERE order_no = order_no AND status = PAID`
    - **6.2** Checks whether a row was updated. Stops when none was. **[Error: Changed in the meantime]**
        - Condition: `updated row count == 0`
    - **6.3** Creates the refund record.
        - `new_refund_id = INSERT Refund(order_no, amount = order.amount, payment_ref = order.payment_ref, state = REQUESTED, attempts = 0, created_at = now)`
- **7** Commits the transaction, then requests the refund. Even if this fails, the cancellation is not rolled back.
    - Calls: `MOD-PAY-001.request(refund_id = new_refund_id, now = now)  [Refund request (MOD-PAY-001): Request one refund]`
    - Use of the result: `refund_state = (returned state == DONE) ? DONE : PENDING`
    - On error busy: `refund_state = PENDING. Goes to the next step`
    - On error not_requestable: `Writes a log. refund_state = PENDING. Goes to the next step`
- **8** Returns the cancel time and the refund progress. **[Ends normally]**
    - `cancelled_at = now`

#### Errors

| Error | Physical name | When | Result for the caller |
|---|---|---|---|
| Order not found | `not_found` | There is no order with this number. | Nothing changes. |
| Cancel not allowed | `not_allowed` | The cancel check refused. | `why_not` is attached. Nothing changes. |
| Changed in the meantime | `changed_meanwhile` | After the order was read and before it was updated, the order status stopped being paid. | The caller must look up the order again. Nothing changes. |

#### Notes

- Because of step 3, even if a cancel request for the same order arrives again, the cancellation and the refund record are made only once. Even if it arrives after the cancel deadline, the stored result is returned.
- In step 7, `not_requestable` is a case that must not happen, because the refund was just created.

#### Constraints

- No other system is called inside the transaction of step 6. (Order cancellation (REQ-ORD-002))

## 5 Reference

### 5.1 Data structures

#### Order `Order`

One order. Only the fields this module reads and writes are listed.

Defined in: The order table in the database design

| Logical name | Physical name | Type | Required | Rule |
|---|---|---|---|---|
| Order number | `order_no` | `integer` | Yes | 1 or more. |
| Order status | `status` | `OrderStatus`<br>Order status (order_status): `PAID` · `PICKING` · `SHIPPED` · `CANCELLED` | Yes | One of the values in section 5.2. |
| Payment time | `paid_at` | `time` | Yes | The time the payment was completed. |
| Paid amount | `amount` | `integer` | Yes | In won. 1 or more. |
| Payment transaction number | `payment_ref` | `text` | Yes | The number given by the provider. 1 to 64 characters. |
| Cancel time | `cancelled_at` | `time` | No | Always present when the order status is cancelled. None otherwise. |
| Cancel reason | `cancel_reason` | `text` | No | At most `REASON_MAX` characters. Always present when the order status is cancelled. None otherwise. |

#### Refund `Refund`

One refund.

Defined in: Section 5.1 of the design of the refund request (MOD-PAY-001)

### 5.2 State transitions

#### Order status

The values of `status` of Order. The only transition this module causes is from paid to cancelled. Initial state: `PAID`

| Logical name | Physical name | Description |
|---|---|---|
| Paid | `PAID` | Payment is done and picking has not started. |
| Picking | `PICKING` | Picking has started. |
| Shipped | `SHIPPED` | The order has been shipped. |
| Cancelled | `CANCELLED` | The order has been cancelled. |

| From | To | When | Operation |
|---|---|---|---|
| Paid | Cancelled | The update in step 6.1 succeeded. | 4.1 Cancel the order |
| Paid | Picking | Picking started. This happens outside this module. |  |
| Picking | Shipped | The order was shipped. This happens outside this module. |  |

### 5.3 Constants

| Logical name | Physical name | Value | Description |
|---|---|---|---|
| Longest cancel reason | `REASON_MAX` | 200 characters | Counted as the number of characters after removing leading and trailing whitespace. |

## 6 Common to all operations

### 6.1 Assumptions and constraints

- The caller (API) checks that the requester is the buyer of this order. This module does not check it.
- The refund amount is always the full paid amount. There are no partial refunds.
- Several calls for the same order may arrive at the same time. The conditional update in step 6.1 stops them from overlapping.
- A cancelled order has exactly one Refund. Both are written in one transaction.

### 6.2 Exception handling

- If a failure such as a storage fault occurs in steps 1 to 6, that failure is passed to the caller. If it occurred inside step 6, the transaction is rolled back and nothing changes.
- If it occurs in step 7, the cancellation is already settled. A log is written and the module ends normally with `refund_state` = `PENDING`.
- If data that breaks the rules of section 5.1 is found, such as a cancelled order with no Refund, that failure is passed to the caller in the same way as a storage fault.
