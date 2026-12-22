# Category

`category` · PRD · Reference · [Database Design](../../database.md)

A group of products; categories form a tree.

Requirements: REQ-PRD-002

## Logical design

| # | Attribute | Key | Type | Required | Refers to | Definition |
|---|---|---|---|---|---|---|
| 1 | Category ID `category_id` | PK | Identifier | ● |  |  |
| 2 | Parent category ID `parent_id` | FK | Identifier |  | Category (`category.category_id`) | Empty for a top-level category. |
| 3 | Name `name` |  | Text(100) | ● |  | The name shown in the category menu. |

### Normalization: 3NF

- Category ID → Parent category ID, Name

## Physical design: `categories`

| # | Column | Logical name | Type | Null | Default | Key | Comment |
|---|---|---|---|---|---|---|---|
| 1 | `category_id` | Category ID | `bigint` GENERATED ALWAYS AS IDENTITY | NOT NULL |  | PK |  |
| 2 | `parent_id` | Parent category ID | `bigint` |  |  | FK |  |
| 3 | `name` | Name | `varchar(100)` | NOT NULL |  |  |  |

```sql
CREATE TABLE categories (
    category_id bigint NOT NULL GENERATED ALWAYS AS IDENTITY,
    parent_id bigint NULL,
    name varchar(100) NOT NULL,
    CONSTRAINT pk_categories PRIMARY KEY (category_id)
);
COMMENT ON TABLE categories IS 'Category';
COMMENT ON COLUMN categories.category_id IS 'Category ID';
COMMENT ON COLUMN categories.parent_id IS 'Parent category ID';
COMMENT ON COLUMN categories.name IS 'Name';
ALTER TABLE categories ADD CONSTRAINT fk_categories_parent_id FOREIGN KEY (parent_id) REFERENCES categories (category_id);
```
