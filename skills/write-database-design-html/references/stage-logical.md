# Step 4: the logical stage

Attributes, keys, and normalization with its record. Read it when you start or change the logical stage.

## 4. Logical stage

Add the attributes and make the model sound.

- **Attributes.** For each entity list what must be known about one instance. Each has a
  `key`, a `name`, a logical `type` (`identifier`, `text`, `integer`, `decimal`, `date`,
  `datetime`, `boolean`, `code`), an optional `length` (`"100"`, `"12,2"`), and
  `required`, a `definition` that says what the value is, and the `requirements` that ask
  for it. Add a `rule` for a business rule on the value.
- **An attribute of type `code` points to a code set and lists no values.** A closed list
  of values (a status, a type, a reason) is written once for the whole project, in the code
  definitions under `docs/design/codes/` (the `write-code-definitions-html` skill), because
  the same list written in the database, on a screen and in an API ends up three different
  lists. Give the attribute `"code_set": "<key of the set>"`. If the set does not exist yet,
  write it with that skill first: this is the point where most sets are created, unless a
  requirement already stated the values. The renderer reads the values from the set (the
  stored value where the set gives one, otherwise the code) and shows them with the name of
  the set. It refuses a set that does not exist, and an attribute that lists `values`
  itself. A code attribute without `code_set` is a warning while the logical stage is a
  draft and the project has no code definitions, and an error otherwise. After adding or
  changing a pointer, render the code definitions again so that their "used in" list is
  current.
- **An attribute does not inherit the entity's requirements.** That a requirement asks for
  members does not mean it asks for a member's birthday. Cite, for each attribute, the
  requirement that needs that fact; if there is none, it is a gap. Identifiers and foreign
  keys are the exception: they follow from the model and need no requirement.
- **Identifier.** Mark the attribute or attributes that identify one instance with
  `"identifier": true`. Prefer an identifier that never changes and carries no meaning; list
  natural candidates such as an email address in `alternate_keys` instead.
- **Foreign keys.** A relationship becomes an attribute on the "many" side with
  `"references": { "entity": "member", "attribute": "member_id" }`. When the referenced
  identifier has several attributes, give those referencing attributes the same
  `"fk": "<label>"` (on the attribute, or inside `references`) so they form one key. Set `"identifying": true` on a relationship when
  the child's identifier contains the parent's.
- **Resolve every many-to-many relationship** with an association entity of `kind`
  `association`: add the entity, add its two relationships, and put
  `"resolved_by": "<entity key>"` on the original relationship, which stays as the
  conceptual view.
- **Do not put physical concerns here**: no data types of a DBMS, no table names, no
  indexes, no audit columns.

### Normalize, and write down how

For each entity:

1. Write down the functional dependencies: which attributes determine which.
2. Check the normal forms in order and fix what fails.

| Form | The entity fails it when | Fix |
|---|---|---|
| 1NF | An attribute holds several values or a repeating group | Move the repeating part to its own entity |
| 2NF | A non-key attribute depends on only part of a composite identifier | Move it to the entity that part identifies |
| 3NF | A non-key attribute depends on another non-key attribute | Move it to the entity the other attribute identifies |
| BCNF | Some attribute set that is not a candidate key determines another attribute | Split so that every determinant is a candidate key |
| 4NF | Two independent multi-valued facts are stored in one entity | Give each fact its own entity |

Bring every entity to **3NF at least and check BCNF**. Go to 4NF or beyond only where an
independent multi-valued fact actually shows up. An attribute that looks redundant but is a
fact of its own is not a violation: the unit price on an order item is the price at the time
of ordering, not a copy of the product's price. Say so in the record.

Record the result in the entity's `normalization`:

```json
{ "form": "BCNF",
  "dependencies": [ { "determinant": ["order_no", "line_no"],
                      "dependents": ["product_id", "quantity", "unit_price"] } ],
  "steps": [ { "violated": "2NF",
               "problem": "The order date was kept on each item, but it depends on the order number alone, a part of the key.",
               "change": "Moved to Order." } ] }
```

`steps` is the history of what was wrong and what was done, so that a later reader knows why
the model is split as it is. Write a step only for a violation that really existed in an
earlier draft; an entity that was right from the start has no steps, and that is normal. An entity left below 3NF needs an `exception` with the reason;
the renderer refuses it otherwise.

Render, show the Logical tab, and ask the user to confirm.
