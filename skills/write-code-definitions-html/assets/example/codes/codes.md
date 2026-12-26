# Online shop: code definitions

Code definitions · [HTML version](codes.html)

The closed lists of values the shop uses: what state an order, a refund and a member can be in.

Each set is the one place its values are written. The database, screen, API and module designs point to a set by its key. Code is the value programs exchange; Stored is what the database keeps when that differs; Name is the word people see. A retired value is no longer given to new data, and data that already has it keeps it.

## Code sets

| Code set | Related functions | Nature | Values | Status |
|---|---|---|---|---|
| [Member status](md/member_status.md) (`member_status`) | Member (MEM), Order (ORD) | State | `ACTIVE` Active, `WITHDRAWN` Withdrawn | Draft |
| [Order status](md/order_status.md) (`order_status`) | Order (ORD) | State | `PAID` Paid, `PICKING` Picking, `SHIPPED` Shipped, `CANCELLED` Cancelled | Draft |
| [Refund status](md/refund_status.md) (`refund_status`) | Order (ORD) | State | `PENDING` Refund pending, `DONE` Refunded | Draft |

## History

| Date | Change | Based on | By |
|---|---|---|---|
| 2026-12-11 | First version: order status, refund status and member status, taken out of the database and API designs. | Database design and API design of the shop | Kim |
