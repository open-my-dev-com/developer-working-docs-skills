# Order

`order` · ORD · Transaction · [Database Design](../../database.md)

One purchase by a member, delivered to one address.

Requirements: REQ-ORD-001, REQ-ORD-002, REQ-ORD-003

## Logical design

| # | Attribute | Key | Type | Required | Refers to | Definition |
|---|---|---|---|---|---|---|
| 1 | Order number `order_no` | PK | Identifier | ● |  |  |
| 2 | Member ID `member_id` | FK | Identifier | ● | Member (`member.member_id`) |  |
| 3 | Address ID `address_id` | FK | Identifier | ● | Delivery address (`delivery_address.address_id`) | Can be changed until picking starts.<br>REQ-ORD-002 |
| 4 | Status `status` |  | Code | ● |  | How far the order has progressed.<br>Order status (order_status): `PAID` Paid, `PICKING` Picking, `SHIPPED` Shipped, `CANCELLED` Cancelled<br>REQ-ORD-001 |
| 5 | Ordered at `ordered_at` |  | Date and time | ● |  | When the order was placed.<br>REQ-ORD-004 |
| 6 | Cancelled at `cancelled_at` |  | Date and time |  |  | When the order was cancelled; empty otherwise. Cancellation is possible within 1 hour of payment.<br>REQ-ORD-001 |

### Normalization: 3NF

- Order number → Member ID, Address ID, Status, Ordered at, Cancelled at
- 3NF: The member's name was kept on the order, but it depends on the member, not on the order. → Removed; the name is read from Member.

## Physical design: `orders`

| # | Column | Logical name | Type | Null | Default | Key | Comment |
|---|---|---|---|---|---|---|---|
| 1 | `order_no` | Order number | `bigint` GENERATED ALWAYS AS IDENTITY | NOT NULL |  | PK |  |
| 2 | `member_id` | Member ID | `bigint` | NOT NULL |  | FK |  |
| 3 | `address_id` | Address ID | `bigint` | NOT NULL |  | FK |  |
| 4 | `status` | Status | `varchar(10)` | NOT NULL | `'PAID'` |  |  |
| 5 | `ordered_at` | Ordered at | `timestamptz` | NOT NULL | `now()` |  |  |
| 6 | `cancelled_at` | Cancelled at | `timestamptz` |  |  |  |  |
| 7 | `deleted_at` (Proposed) |  | `timestamptz` |  |  |  | When the order was hidden from lists; empty while it is visible. |

No requirement asks for these. Each one is either taken up as a requirement and then cited, or removed. The stage cannot be confirmed while any remain.

- Check constraints `ck_orders_status` `status IN ('PAID', 'PICKING', 'SHIPPED', 'CANCELLED')`: Only the status values of the logical design can be stored.

- Index `ix_orders_member_ordered` (member_id, ordered_at): A member's order history is listed newest first.

```sql
CREATE TABLE orders (
    order_no bigint NOT NULL GENERATED ALWAYS AS IDENTITY,
    member_id bigint NOT NULL,
    address_id bigint NOT NULL,
    status varchar(10) DEFAULT 'PAID' NOT NULL,
    ordered_at timestamptz DEFAULT now() NOT NULL,
    cancelled_at timestamptz NULL,
    CONSTRAINT pk_orders PRIMARY KEY (order_no),
    CONSTRAINT ck_orders_status CHECK (status IN ('PAID', 'PICKING', 'SHIPPED', 'CANCELLED'))
);
CREATE INDEX ix_orders_member_ordered ON orders (member_id, ordered_at DESC);
COMMENT ON TABLE orders IS 'Order';
COMMENT ON COLUMN orders.order_no IS 'Order number';
COMMENT ON COLUMN orders.member_id IS 'Member ID';
COMMENT ON COLUMN orders.address_id IS 'Address ID';
COMMENT ON COLUMN orders.status IS 'Status';
COMMENT ON COLUMN orders.ordered_at IS 'Ordered at';
COMMENT ON COLUMN orders.cancelled_at IS 'Cancelled at';
ALTER TABLE orders ADD CONSTRAINT fk_orders_member_id FOREIGN KEY (member_id) REFERENCES members (member_id);
ALTER TABLE orders ADD CONSTRAINT fk_orders_address_id FOREIGN KEY (address_id) REFERENCES delivery_addresses (address_id);
```
