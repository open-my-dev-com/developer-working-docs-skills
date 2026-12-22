# Delivery address

`delivery_address` · MEM · Master · [Database Design](../../database.md)

A place a member has registered to receive orders.

Requirements: REQ-MEM-003

## Logical design

| # | Attribute | Key | Type | Required | Refers to | Definition |
|---|---|---|---|---|---|---|
| 1 | Address ID `address_id` | PK | Identifier | ● |  |  |
| 2 | Member ID `member_id` | FK | Identifier | ● | Member (`member.member_id`) |  |
| 3 | Recipient `recipient` |  | Text(100) | ● |  | Who receives the parcel; may differ from the member.<br>REQ-MEM-006 |
| 4 | Postal code `postal_code` |  | Text(10) | ● |  | Postal code of the address.<br>REQ-MEM-006 |
| 5 | Address `address_line` |  | Text(200) | ● |  | Street address down to the room number.<br>REQ-MEM-006 |
| 6 | Default address `is_default` |  | Yes/No | ● |  | The address offered first when ordering. At most one default per member.<br>REQ-MEM-006 |

### Normalization: 3NF

- Address ID → Member ID, Recipient, Postal code, Address, Default address

## Physical design: `delivery_addresses`

| # | Column | Logical name | Type | Null | Default | Key | Comment |
|---|---|---|---|---|---|---|---|
| 1 | `address_id` | Address ID | `bigint` GENERATED ALWAYS AS IDENTITY | NOT NULL |  | PK |  |
| 2 | `member_id` | Member ID | `bigint` | NOT NULL |  | FK |  |
| 3 | `recipient` | Recipient | `varchar(100)` | NOT NULL |  |  |  |
| 4 | `postal_code` | Postal code | `varchar(10)` | NOT NULL |  |  |  |
| 5 | `address_line` | Address | `varchar(200)` | NOT NULL |  |  |  |
| 6 | `is_default` | Default address | `boolean` | NOT NULL | `false` |  |  |

- Index `ix_delivery_addresses_member` (member_id): Addresses are always listed per member.

```sql
CREATE TABLE delivery_addresses (
    address_id bigint NOT NULL GENERATED ALWAYS AS IDENTITY,
    member_id bigint NOT NULL,
    recipient varchar(100) NOT NULL,
    postal_code varchar(10) NOT NULL,
    address_line varchar(200) NOT NULL,
    is_default boolean DEFAULT false NOT NULL,
    CONSTRAINT pk_delivery_addresses PRIMARY KEY (address_id)
);
CREATE INDEX ix_delivery_addresses_member ON delivery_addresses (member_id);
COMMENT ON TABLE delivery_addresses IS 'Delivery address';
COMMENT ON COLUMN delivery_addresses.address_id IS 'Address ID';
COMMENT ON COLUMN delivery_addresses.member_id IS 'Member ID';
COMMENT ON COLUMN delivery_addresses.recipient IS 'Recipient';
COMMENT ON COLUMN delivery_addresses.postal_code IS 'Postal code';
COMMENT ON COLUMN delivery_addresses.address_line IS 'Address';
COMMENT ON COLUMN delivery_addresses.is_default IS 'Default address';
ALTER TABLE delivery_addresses ADD CONSTRAINT fk_delivery_addresses_member_id FOREIGN KEY (member_id) REFERENCES members (member_id);
```
