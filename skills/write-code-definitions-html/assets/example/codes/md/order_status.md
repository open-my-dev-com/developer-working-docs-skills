# Order status (`order_status`)

How far an order has progressed, from payment to shipment or cancellation.

- Nature: State
- Related functions: Order (ORD)
- Status: Draft
- Basis: Defined by: Example data (written for this example; a real set names its requirements or decisions)

## Values

| # | Code | Name | Meaning | State |
|---|---|---|---|---|
| 1 | `PAID` | Paid | The payment was received and nothing has been picked yet. | In use |
| 2 | `PICKING` | Picking | The warehouse has started collecting the goods. | In use |
| 3 | `SHIPPED` | Shipped | The goods were handed to the carrier. | In use |
| 4 | `CANCELLED` | Cancelled | The order was cancelled and will not be shipped. | In use |

## Allowed changes

| From | To | When |
|---|---|---|
| (start) | Paid `PAID` | The order is placed and the payment succeeds. |
| Paid `PAID` | Picking `PICKING` | A warehouse worker starts picking. |
| Picking `PICKING` | Shipped `SHIPPED` | The shipment is registered. |
| Paid `PAID` | Cancelled `CANCELLED` | The member or staff cancels before picking starts. |

A change that is not listed here is not allowed.

## Used in

- Database design: Order (order): Status (status)

## History

| Date | Change | By |
|---|---|---|
| 2026-12-11 | New. | Kim |
