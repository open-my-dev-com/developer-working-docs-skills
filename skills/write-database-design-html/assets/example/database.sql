-- Online shop: database design
-- PostgreSQL 17
-- Generated from docs/design/database/source. Do not edit; change the source and render again.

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

CREATE TABLE members (
    member_id bigint NOT NULL GENERATED ALWAYS AS IDENTITY,
    email varchar(254) NOT NULL,
    password_hash varchar(255) NOT NULL,
    name varchar(100) NOT NULL,
    status varchar(10) DEFAULT 'ACTIVE' NOT NULL,
    joined_at timestamptz DEFAULT now() NOT NULL,
    withdrawn_at timestamptz NULL,
    CONSTRAINT pk_members PRIMARY KEY (member_id),
    CONSTRAINT uk_members_1 UNIQUE (email)
);
CREATE INDEX ix_members_status ON members (status);
COMMENT ON TABLE members IS 'Member';
COMMENT ON COLUMN members.member_id IS 'Member ID';
COMMENT ON COLUMN members.email IS 'Email address';
COMMENT ON COLUMN members.password_hash IS 'Password hash';
COMMENT ON COLUMN members.name IS 'Name';
COMMENT ON COLUMN members.status IS 'Status';
COMMENT ON COLUMN members.joined_at IS 'Joined at';
COMMENT ON COLUMN members.withdrawn_at IS 'Withdrawn at';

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

ALTER TABLE categories ADD CONSTRAINT fk_categories_parent_id FOREIGN KEY (parent_id) REFERENCES categories (category_id);
ALTER TABLE delivery_addresses ADD CONSTRAINT fk_delivery_addresses_member_id FOREIGN KEY (member_id) REFERENCES members (member_id);
ALTER TABLE orders ADD CONSTRAINT fk_orders_member_id FOREIGN KEY (member_id) REFERENCES members (member_id);
ALTER TABLE orders ADD CONSTRAINT fk_orders_address_id FOREIGN KEY (address_id) REFERENCES delivery_addresses (address_id);
ALTER TABLE products ADD CONSTRAINT fk_products_category_id FOREIGN KEY (category_id) REFERENCES categories (category_id);
ALTER TABLE order_items ADD CONSTRAINT fk_order_items_order_no FOREIGN KEY (order_no) REFERENCES orders (order_no) ON DELETE CASCADE;
ALTER TABLE order_items ADD CONSTRAINT fk_order_items_product_id FOREIGN KEY (product_id) REFERENCES products (product_id);
ALTER TABLE payments ADD CONSTRAINT fk_payments_order_no FOREIGN KEY (order_no) REFERENCES orders (order_no);
