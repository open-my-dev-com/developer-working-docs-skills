# Payment

`payment` · ORD · Transaction · [Database Design](../../database.md)

The payment made for an order.

Requirements: REQ-ORD-005

## Logical design

| # | Attribute | Key | Type | Required | Refers to | Definition |
|---|---|---|---|---|---|---|
| 1 | Payment ID `payment_id` | PK | Identifier | ● |  |  |
| 2 | Order number `order_no` | FK/AK | Identifier | ● | Order (`order.order_no`) |  |
| 3 | Amount `amount` |  | Decimal(12,2) | ● |  | The amount charged. |
| 4 | Paid at `paid_at` |  | Date and time | ● |  | When the payment succeeded. The 1 hour for cancellation counts from here.<br>REQ-ORD-001 |

Alternate keys (AK): Order number

### Normalization: BCNF

- Payment ID → Order number, Amount, Paid at

## Physical design: `payments`

| # | Column | Logical name | Type | Null | Default | Key | Comment |
|---|---|---|---|---|---|---|---|
| 1 | `payment_id` | Payment ID | `bigint` GENERATED ALWAYS AS IDENTITY | NOT NULL |  | PK |  |
| 2 | `order_no` | Order number | `bigint` | NOT NULL |  | FK/AK |  |
| 3 | `amount` | Amount | `numeric(12,2)` | NOT NULL |  |  |  |
| 4 | `paid_at` | Paid at | `timestamptz` | NOT NULL |  |  |  |
| 5 | `created_at` |  (audit) | `timestamptz` | NOT NULL | `now()` |  | When the row was created. |

```sql
CREATE TABLE payments (
    payment_id bigint NOT NULL GENERATED ALWAYS AS IDENTITY,
    order_no bigint NOT NULL,
    amount numeric(12,2) NOT NULL,
    paid_at timestamptz NOT NULL,
    created_at timestamptz DEFAULT now() NOT NULL,
    CONSTRAINT pk_payments PRIMARY KEY (payment_id),
    CONSTRAINT uk_payments_1 UNIQUE (order_no)
);
COMMENT ON TABLE payments IS 'Payment';
COMMENT ON COLUMN payments.payment_id IS 'Payment ID';
COMMENT ON COLUMN payments.order_no IS 'Order number';
COMMENT ON COLUMN payments.amount IS 'Amount';
COMMENT ON COLUMN payments.paid_at IS 'Paid at';
COMMENT ON COLUMN payments.created_at IS 'When the row was created.';
ALTER TABLE payments ADD CONSTRAINT fk_payments_order_no FOREIGN KEY (order_no) REFERENCES orders (order_no);
```
