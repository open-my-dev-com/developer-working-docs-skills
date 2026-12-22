# Product

`product` · PRD · Master · [Database Design](../../database.md)

Something the shop sells.

Requirements: REQ-PRD-001

## Logical design

| # | Attribute | Key | Type | Required | Refers to | Definition |
|---|---|---|---|---|---|---|
| 1 | Product ID `product_id` | PK | Identifier | ● |  |  |
| 2 | Category ID `category_id` | FK | Identifier | ● | Category (`category.category_id`) |  |
| 3 | Name `name` |  | Text(200) | ● |  | The name shown to members. |
| 4 | Price `price` |  | Decimal(12,2) | ● |  | The current selling price. |

### Normalization: 3NF

- Product ID → Category ID, Name, Price
- 3NF: The category name was kept on the product, but it depends on the category. → Moved to Category.

## Physical design: `products`

| # | Column | Logical name | Type | Null | Default | Key | Comment |
|---|---|---|---|---|---|---|---|
| 1 | `product_id` | Product ID | `bigint` GENERATED ALWAYS AS IDENTITY | NOT NULL |  | PK |  |
| 2 | `category_id` | Category ID | `bigint` | NOT NULL |  | FK |  |
| 3 | `name` | Name | `varchar(200)` | NOT NULL |  |  |  |
| 4 | `price` | Price | `numeric(12,2)` | NOT NULL |  |  |  |

- Index `ix_products_category` (category_id): Products are listed by category.

```sql
CREATE TABLE products (
    product_id bigint NOT NULL GENERATED ALWAYS AS IDENTITY,
    category_id bigint NOT NULL,
    name varchar(200) NOT NULL,
    price numeric(12,2) NOT NULL,
    CONSTRAINT pk_products PRIMARY KEY (product_id)
);
CREATE INDEX ix_products_category ON products (category_id);
COMMENT ON TABLE products IS 'Product';
COMMENT ON COLUMN products.product_id IS 'Product ID';
COMMENT ON COLUMN products.category_id IS 'Category ID';
COMMENT ON COLUMN products.name IS 'Name';
COMMENT ON COLUMN products.price IS 'Price';
ALTER TABLE products ADD CONSTRAINT fk_products_category_id FOREIGN KEY (category_id) REFERENCES categories (category_id);
```
