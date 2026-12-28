# Online shop: database design

Database Design · [HTML](database.html)

Data the renewed online shop keeps about members, their orders and what was ordered.

## Stages

- Conceptual design: Confirmed (Lee, 2026-12-10)
- Logical design: Confirmed (Lee, 2026-12-12)
- Physical design: Draft
- DBMS: PostgreSQL 17
- Naming rule: Lowercase words joined by underscores; table names plural; no reserved words.
- DDL run: Passed PostgreSQL 16.15, 2026-12-08. Run on 16.15, not on 17; to be run again on the target version.

## Proposals waiting for a decision

Proposals of the decision register this design waits on. Each is approved or rejected there; the design cannot be confirmed while one waits.

| ID | Item | Why | Where |
|---|---|---|---|
| DEC-001 | Hide orders instead of deleting them | Add a column that records when an order was hidden from lists, so that orders are never physically deleted. | orders.deleted_at |

## Conventions

| Convention | Rule | Requirements |
|---|---|---|
| `audit` | A table that records money keeps when each row was created. | REQ-COM-004 |

## Looked up for this version

- Identity columns (GENERATED ... AS IDENTITY) instead of serial: https://www.postgresql.org/docs/17/ddl-identity-columns.html (2026-12-05)
- timestamptz for points in time; identifier length limit of 63 bytes: https://www.postgresql.org/docs/17/datatype-datetime.html (2026-12-05)

## Expected rows

| Table | Rows | Growth | Based on |
| --- | --- | --- | --- |
| `delivery_addresses` | 1,000 or more, fewer than 10,000 | one or two a member | Worked out from the number of members. |
| `members` | about 3,000 (1,000 or more, fewer than 10,000) | about 5,000 a year | Purchasing team, meeting of 2026-12-01 |
| `orders` | 100,000 or more, fewer than 1,000,000 | about 44,000 a year at 120 orders a day | Phone orders of the last 12 months: 120 a day. Counted three years after launch. |
| `order_items` | 100,000 or more, fewer than 1,000,000 | about 3 an order | Worked out from orders. |
| `payments` | 10,000 or more, fewer than 100,000 | one an order, more when a payment is retried | Worked out from orders. |
| `categories` | 10 or more, fewer than 100 |  | "About thirty categories", purchasing team, 2026-12-01 |
| `products` | 1,000 or more, fewer than 10,000 |  | "A little over a thousand products", purchasing team, 2026-12-01 |


## Conceptual design

```mermaid
erDiagram
    category["Category"]
    delivery_address["Delivery address"]
    member["Member"]
    order["Order"]
    payment["Payment"]
    product["Product"]
    member ||..o{ delivery_address : "keeps"
    member ||..o{ order : "places"
    delivery_address ||..o{ order : "receives"
    order }o..|{ product : "contains"
    category ||..o{ product : "groups"
    category |o..o{ category : "is the parent of"
    order ||..o| payment : "is paid by"
```

## Physical design

```mermaid
erDiagram
    category["categories"] {
        bigint category_id PK
        bigint parent_id FK
        varchar name
    }
    delivery_address["delivery_addresses"] {
        bigint address_id PK
        bigint member_id FK
        varchar recipient
        varchar postal_code
        varchar address_line
        boolean is_default
    }
    member["members"] {
        bigint member_id PK
        varchar email AK
        varchar password_hash
        varchar name
        varchar status
        timestamptz joined_at
        timestamptz withdrawn_at
    }
    order["orders"] {
        bigint order_no PK
        bigint member_id FK
        bigint address_id FK
        varchar status
        timestamptz ordered_at
        timestamptz cancelled_at
    }
    order_item["order_items"] {
        bigint order_no PK,FK,AK
        smallint line_no PK
        bigint product_id FK,AK
        integer quantity
        numeric unit_price
    }
    payment["payments"] {
        bigint payment_id PK
        bigint order_no FK,AK
        numeric amount
        timestamptz paid_at
        timestamptz created_at
    }
    product["products"] {
        bigint product_id PK
        bigint category_id FK
        varchar name
        numeric price
    }
    member ||..o{ delivery_address : " "
    member ||..o{ order : " "
    delivery_address ||..o{ order : " "
    order ||--|{ order_item : " "
    product ||..o{ order_item : " "
    category ||..o{ product : " "
    category |o..o{ category : " "
    order ||..o| payment : " "
```

## Entities

| Entity | Area | Table | Definition |
|---|---|---|---|
| [Delivery address](md/member(MEM)/delivery_address.md) | MEM | `delivery_addresses` | A place a member has registered to receive orders. |
| [Member](md/member(MEM)/member.md) | MEM | `members` | A person who has signed up and can order. |
| [Order](md/order(ORD)/order.md) | ORD | `orders` | One purchase by a member, delivered to one address. |
| [Order item](md/order(ORD)/order_item.md) | ORD | `order_items` | One product within an order, with the quantity and the price at the time of ordering. |
| [Payment](md/order(ORD)/payment.md) | ORD | `payments` | The payment made for an order. |
| [Category](md/product(PRD)/category.md) | PRD | `categories` | A group of products; categories form a tree. |
| [Product](md/product(PRD)/product.md) | PRD | `products` | Something the shop sells. |

## Relationships

| Entity | Relationship | Entity | Requirements |
|---|---|---|---|
| Member (exactly one) | keeps | Delivery address (zero or more) | REQ-MEM-003 |
| Member (exactly one) | places | Order (zero or more) | REQ-ORD-001 |
| Delivery address (exactly one) | receives | Order (zero or more) | REQ-ORD-002 |
| Order (zero or more) | contains | Product (one or more) | REQ-ORD-004 |
| Order (exactly one) | consists of | Order item (one or more) |  |
| Product (exactly one) | is ordered as | Order item (zero or more) |  |
| Category (exactly one) | groups | Product (zero or more) | REQ-PRD-002 |
| Category (zero or one) | is the parent of | Category (zero or more) | REQ-PRD-002 |
| Order (exactly one) | is paid by | Payment (zero or one) | REQ-ORD-005 |

## Requirements reflected in the design

| Requirement | Title | Rests on it |
|---|---|---|
| `REQ-COM-002` |  | Member: Password hash |
| `REQ-COM-004` |  | Convention: audit |
| `REQ-MEM-001` |  | Member<br>Member: Email address<br>Member: Name<br>Member: Joined at |
| `REQ-MEM-002` |  | Member<br>Member: Status<br>Member: Withdrawn at |
| `REQ-MEM-003` |  | Delivery address<br>Member / keeps / Delivery address |
| `REQ-MEM-006` |  | Delivery address: Recipient<br>Delivery address: Postal code<br>Delivery address: Address<br>Delivery address: Default address |
| `REQ-ORD-001` |  | Order<br>Order: Status<br>Order: Cancelled at<br>Payment: Paid at<br>Member / places / Order |
| `REQ-ORD-002` |  | Order<br>Order: Address ID<br>Delivery address / receives / Order |
| `REQ-ORD-003` |  | Order |
| `REQ-ORD-004` |  | Order: Ordered at<br>Order item<br>Order item: Quantity<br>Order item: Unit price<br>Order / contains / Product |
| `REQ-ORD-005` |  | Payment<br>Payment: Amount<br>Order / is paid by / Payment |
| `REQ-PRD-001` |  | Product<br>Product: Name<br>Product: Price |
| `REQ-PRD-002` |  | Category<br>Category: Name<br>Category / groups / Product<br>Category / is the parent of / Category |

## Requirements that need no data

- `REQ-COM-001` A response time target; it constrains indexes, not what is stored.
- `REQ-COM-003` Supported browsers; no data.

## History

- 2026-12-10 [Conceptual design] First conceptual model from the agreed requirements. (Requirements specification docs/requirements/requirements.html)
- 2026-12-12 [Logical design] Attributes and identifiers added; the order and product relationship resolved into order items; normalized to 3NF. (Requirements specification docs/requirements/requirements.html)
- 2026-12-15 [Physical design] Tables for PostgreSQL 17 as fixed by the architecture design. (System architecture design docs/design/architecture/architecture.md)

_Generated from source/. Do not edit this file; change the source and render again._
