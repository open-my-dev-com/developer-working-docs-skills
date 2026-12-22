# Refund status (`refund_status`)

Whether the money of a cancelled order has gone back to the member, as the member is told.

- Nature: State
- Related functions: Order (ORD)
- Status: Draft
- Basis: Defined by: Example data (written for this example)

## Values

| # | Code | Name | Meaning | State |
|---|---|---|---|---|
| 1 | `PENDING` | Refund pending | The refund was requested from the payment provider and its result is not known yet. | In use |
| 2 | `DONE` | Refunded | The payment provider confirmed the refund. | In use |

## Allowed changes

| From | To | When |
|---|---|---|
| (start) | Refund pending `PENDING` | The order is cancelled and the refund request is sent. |
| Refund pending `PENDING` | Refunded `DONE` | The payment provider confirms the refund. |

A change that is not listed here is not allowed.

## Used in

No design points to this set yet.
