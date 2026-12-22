# Order item

`order_item` · ORD · Association · [Database Design](../../database.md)

One product within an order, with the quantity and the price at the time of ordering.

Requirements: REQ-ORD-004

## Logical design

| # | Attribute | Key | Type | Required | Refers to | Definition |
|---|---|---|---|---|---|---|
| 1 | Order number `order_no` | PK/FK/AK | Identifier | ● | Order (`order.order_no`) |  |
| 2 | Line number `line_no` | PK | Integer | ● |  |  |
| 3 | Product ID `product_id` | FK/AK | Identifier | ● | Product (`product.product_id`) |  |
| 4 | Quantity `quantity` |  | Integer | ● |  | How many of the product were ordered. 1 or more. |
| 5 | Unit price `unit_price` |  | Decimal(12,2) | ● |  | The price when the order was placed; later price changes do not affect it. |

Alternate keys (AK): Order number, Product ID

### Normalization: BCNF

- Order number, Line number → Product ID, Quantity, Unit price
- 2NF: The order date was kept on each item, but it depends on the order number alone, a part of the key. → Moved to Order.
- 3NF: The product name was kept on the item, but it depends on the product. → Removed. The unit price stays: it is the price at the time of ordering, a fact about the item.

## Physical design: `order_items`

| # | Column | Logical name | Type | Null | Default | Key | Comment |
|---|---|---|---|---|---|---|---|
| 1 | `order_no` | Order number | `bigint` | NOT NULL |  | PK/FK/AK |  |
| 2 | `line_no` | Line number | `smallint` | NOT NULL |  | PK |  |
| 3 | `product_id` | Product ID | `bigint` | NOT NULL |  | FK/AK |  |
| 4 | `quantity` | Quantity | `integer` | NOT NULL |  |  |  |
| 5 | `unit_price` | Unit price | `numeric(12,2)` | NOT NULL |  |  |  |

- Index `ix_order_items_product` (product_id): Sales per product are counted from the items.

```sql
CREATE TABLE order_items (
    order_no bigint NOT NULL,
    line_no smallint NOT NULL,
    product_id bigint NOT NULL,
    quantity integer NOT NULL,
    unit_price numeric(12,2) NOT NULL,
    CONSTRAINT pk_order_items PRIMARY KEY (order_no, line_no),
    CONSTRAINT uk_order_items_1 UNIQUE (order_no, product_id)
);
CREATE INDEX ix_order_items_product ON order_items (product_id);
COMMENT ON TABLE order_items IS 'Order item';
COMMENT ON COLUMN order_items.order_no IS 'Order number';
COMMENT ON COLUMN order_items.line_no IS 'Line number';
COMMENT ON COLUMN order_items.product_id IS 'Product ID';
COMMENT ON COLUMN order_items.quantity IS 'Quantity';
COMMENT ON COLUMN order_items.unit_price IS 'Unit price';
ALTER TABLE order_items ADD CONSTRAINT fk_order_items_order_no FOREIGN KEY (order_no) REFERENCES orders (order_no) ON DELETE CASCADE;
ALTER TABLE order_items ADD CONSTRAINT fk_order_items_product_id FOREIGN KEY (product_id) REFERENCES products (product_id);
```
