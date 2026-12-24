# Step 5: the physical stage

Where the DBMS and its version come from, what is looked up for that version, tables, columns and indexes, what differs between products, how many rows, and running the DDL. Read it when you start or change the physical stage.

## Contents

- 5. Physical stage

## 5. Physical stage

### The DBMS comes from the architecture

The physical stage needs a DBMS **and its version**, and this skill does not choose them.
The renderer reads them from the system architecture: the `database` component in
`docs/design/architecture/source/components.json`. Do not repeat the product or the version in this
design's `project.json`; a value that differs from the architecture is an error.

- No architecture design yet, or its database is still waiting for a decision: the physical
  stage cannot start. Say so, and that it waits for the architecture.
- The architecture has several databases: say which one this design is for,
  `"dbms": { "component": "<component key>" }`.
- A project with no architecture design at all (a small tool, an existing system) may give
  `dbms.product`, `dbms.version` and `dbms.source` (an object: `{ "label": "Kim, 2026-12-05" }`) in `project.json` instead. Ask the user
  for them; do not pick them.
- When the physical stage is confirmed, record what it was confirmed for:
  `"stages": { "physical": { "status": "confirmed", "dbms": "PostgreSQL 17", ... } }`. If the
  architecture later changes the product or the version, the renderer refuses the
  confirmed stage: set it back to draft and review every type and every piece of syntax.

### Look it up for that version

Types, limits and syntax differ between products and between versions of one product. What
you remember is not good enough. Before choosing, read the documentation **of that
version**, and record what you looked up in `project.json`:

```json
"dbms": { "checked": [
  { "what": "Identity columns (GENERATED ... AS IDENTITY) instead of serial",
    "ref": "https://www.postgresql.org/docs/17/ddl-identity-columns.html", "on": "2026-12-05" },
  { "what": "timestamptz for points in time; identifier length limit of 63 bytes",
    "ref": "https://www.postgresql.org/docs/17/datatype-datetime.html", "on": "2026-12-05" } ] }
```

Record every choice that depends on the version: how keys are generated, date and time
types, text and binary types, JSON, the length limit of names, reserved words. Do not use a
type or a feature the vendor has deprecated when a current one exists. Without web access,
register a question in the decision register for someone who can look it up; the physical
stage does not start on guesses.

### Tables, columns and indexes

For that product and version:

- **Names.** Follow the usual convention of that DBMS for case, length and reserved words,
  write the rule into `project.json` under `naming.rule`, and set `naming.max_length` to the
  product's limit so that the renderer checks it. The logical name stays beside the physical
  one everywhere.
- **Columns.** Map every attribute to a column in `physical.columns`, in the order the table
  should have. A column has `attribute` (the attribute key), `name`, `type`, `nullable`, and
  optionally `default`, `options` (text placed after the type, such as an identity or
  auto-increment clause) and `comment`. Leave `comment` out for a column that has an
  attribute: the attribute's name is used. A column with no attribute behind it, such as a
  creation timestamp, has no `attribute`; it must say in `comment` what it is for and name
  the `convention` or the `requirements` that ask for it. An attribute deliberately left
  without a column goes into `physical.omitted` with the reason, as an object of
  attribute key and reason: `"omitted": { "age": "Derived from birth_date." }`.
- **Keys.** The primary key follows from the identifier attributes; `physical.primary_key`
  (a list of column names) overrides it when the table's key differs. A reference says what
  happens to the row when its owner is removed with `on_delete` inside `references`
  (`"references": { "entity": "order", "attribute": "order_no", "on_delete": "CASCADE" }`),
  in the product's own words; ask the user, do not choose it.
- **Indexes.** An index has `name`, `columns`, `reason`, and `"unique": true` when it also
  enforces uniqueness. Add an index only for a way of reading the data that a requirement implies,
  a few rows out of many, and say in `reason` which reading that is. Primary keys and unique
  keys are indexed already. An index costs on every write.
- **Denormalization.** Only for a measured or clearly foreseeable need. Record `what`,
  `reason` and `cost` in `physical.denormalization`; the cost is what must now be kept
  consistent by hand.

### What differs between products

Everything that differs between products (types, keys that count up, defaults, time
columns, partitions, table options, extra statements) is written into the design in that
product's own syntax. **Before writing a physical definition, read
`references/physical.md`, "What differs between products"**: it says where each of these
goes in the source and what the renderer does with it.

### How many rows

Every table says about how many rows it will hold, to the order of magnitude, with who said
so; indexes and partitioning are judged by it. **Read `references/physical.md`, "How many
rows", before asking**: it has the question to put, the `volume` fields and what follows
from a large table.

### Run the DDL

If a database of that product is at hand, run `database.sql` against an empty database, fix
what it rejects, and record the run in `project.json`:

```json
"ddl_run": { "on": "2026-12-08", "against": "PostgreSQL 17.2", "result": "passed" }
```

`against` is the product and the exact version it was run on. When that is not the target
version, say so in `note`. When no database is at hand, leave `ddl_run` out: the document
then says the DDL has not been run, which is true. Never record a run that did not happen.
A stage whose DDL failed cannot be confirmed.

Render, show the Physical tab, and ask the user to confirm.
