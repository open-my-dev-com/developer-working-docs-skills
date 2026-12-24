# Physical stage: details

Read before writing a physical definition.

## Contents

- What differs between products
- How many rows

## What differs between products

The renderer knows very little about any product, on purpose: what it knew would be out of
date. It writes what the design says. So everything that differs between products is written
into the design in that product's own syntax, after you have read it in the documentation
of the version in use, and recorded under `dbms.checked`.

Go through this list for the product and version. It says what to look up, not what the
answer is:

| Look up | It decides |
|---|---|
| How a key value is generated (identity, auto increment, sequence) | the `options` of identifier columns, or a sequence under `statements` |
| Types for whole numbers, exact decimals and money | `type` |
| Types for text: fixed, variable, unlimited; whether length counts bytes or characters | `type` |
| Types for date, time and a point in time, with or without time zone | `type` |
| Boolean, JSON, binary, UUID: whether there is a type, and what is used when there is none | `type` |
| Character set and collation; where they are set (database, table, column) | `options` of the table or the column |
| Longest allowed name; case folding; reserved words | `naming.max_length`, `naming.rule` |
| Default values and the function for the current time | `default` |
| How comments on tables and columns are written | the renderer handles PostgreSQL, Oracle, MySQL and MariaDB; for another product use `statements` |
| Storage settings that must be chosen (engine, tablespace, file group, schema) | `options` of the table |
| Index kinds beyond the plain one: ordering, partial, on an expression, covering, clustered | `kind`, `definition` of the index |
| Check constraints: supported, and enforced? | `checks` |
| Partitioning: by what, how partitions are created | `options`, `statements` |

Where the design holds product-specific syntax:

```json
"physical": {
  "table": "orders",
  "columns": [ { "attribute": "order_no", "name": "order_no", "type": "bigint",
                 "options": "GENERATED ALWAYS AS IDENTITY" } ],
  "checks": [ { "name": "ck_orders_status", "expression": "status IN ('P', 'K', 'S', 'C')",
                "reason": "Only the status values of the logical design can be stored." } ],
  "options": [ { "clause": "PARTITION BY RANGE (ordered_at)",
                 "reason": "Orders older than five years are removed a year at a time (REQ-ORD-008).",
                 "checked": "https://www.postgresql.org/docs/17/ddl-partitioning.html, 2026-12-05" } ],
  "indexes": [ { "name": "ix_orders_member_ordered", "columns": ["member_id", "ordered_at"],
                 "definition": "(member_id, ordered_at DESC)",
                 "checked": "https://www.postgresql.org/docs/17/indexes-ordering.html, 2026-12-05",
                 "reason": "A member's order history is listed newest first." } ],
  "statements": [ { "sql": "CREATE TABLE orders_2026 PARTITION OF orders FOR VALUES FROM ('2026-01-01') TO ('2027-01-01')",
                    "reason": "The partition for the first year." } ] }
```

- `checks`: a check constraint, `name` and `expression`, with the `requirements` whose rule
  it enforces or a `reason`. Use one for the allowed values of a code and for rules a
  requirement states about a single row.
- `options` of the table: clauses placed after the closing parenthesis of `CREATE TABLE`, in
  order, each with the `reason` it is there.
- An index normally lists `columns`. When it needs more, `kind` is placed between `CREATE`
  and `INDEX` and `definition` replaces the column list (keep `columns` for the reader).
  Either needs `checked`.
- `statements`: anything else that belongs to the table and must run after it, each with a
  `reason`.

Write no clause you have not read in that version's documentation, and none without a
reason from the requirements or the expected rows. A setting chosen "because it is the
usual one" is a proposal: register it and let the user decide.

The renderer writes the DDL from this: tables, primary and unique keys, check constraints,
foreign keys, indexes, comments and the statements you added. Read `database.sql` after
rendering.

## How many rows

Indexes and partitioning are judged by how big a table gets, so every table says about how
many rows it will hold. **The order of magnitude is enough.** People rarely know the exact
number, and it does not matter whether a table has 300 thousand rows or 500 thousand; it
matters whether it has thousands or millions.

```json
"physical": { "table": "orders",
  "volume": { "magnitude": 5, "growth": "about 44,000 a year at 120 orders a day",
              "basis": "Phone orders of the last 12 months: 120 a day. Counted three years after launch." } }
```

- `magnitude` n means 10^n or more and fewer than 10^(n+1): 3 is thousands, 4 is tens of
  thousands, 5 is hundreds of thousands, 6 is millions.
- When someone gives a figure they are sure of, write it as `rows` instead (`"rows": 3000`);
  the magnitude follows from it.
- When they are not sure ("more than a hundred thousand, I think"), take the magnitude they
  are sure of (5) and do not turn it into a number. When they hesitate between two
  magnitudes, take the larger: a design sized for the larger still works for the smaller.
- `growth` says how it grows, in their words or worked out (rows a year, rows an order).
  After a few years growth, not today's count, decides the magnitude; say which you mean in
  `basis`.
- `basis`: who said it, or how it follows from the usage figures of the architecture
  (orders a day, members). Derive the tables that follow from others (order items from
  orders) instead of asking about each.
- Ask in terms the person can answer: "how many orders a day, roughly?", "hundreds of
  products, or thousands?". Do not ask for row counts.
- When nobody can say even the magnitude, register a question in the decision register and
  list its id: `"volume": { "decisions": ["DEC-021"] }`. The stage cannot be confirmed until
  it is answered.

Use it as follows, and check the documentation of the product for anything beyond this:

- A table of a few hundred rows needs no index beyond its keys; the renderer warns when one
  has any.
- Consider partitioning only for the largest tables, and mainly when old rows are removed or
  archived by age. Give the reasoning in the `reason` of the `options` entry that makes the
  partition; never partition because a table "might get big".
