# Step 3: the conceptual stage

Entities and how they relate. Read it when you start or change the conceptual stage.

## 3. Conceptual stage

Find the things the business keeps information about, and how they relate.

- **Entities.** Look for nouns in the requirements that have many instances, each
  distinguishable, about which something must be remembered: member, order, product. A value
  that only describes something else (an email address, a status) is an attribute, not an
  entity. Something the system does (cancel, notify) is not an entity either, though the
  record that it happened may be.
- For each entity write a `name` in the project's language, a stable lowercase `key`, a
  one-sentence `definition` that says what one instance is, optionally a `kind`
  (`master`, `transaction`, `association`, `history`, `reference`), and the `requirements`
  it comes from.
- **Every entity cites the requirements that ask for it.** One that none asks for is a gap:
  go back to step 2. The only exception is an association entity that resolves a
  many-to-many relationship, which follows from that relationship.
- **Relationships.** For each pair that is connected, say how many of each side relate to
  one of the other, and name the relationship with a verb.

`relationships.json` holds a list of:

```json
{ "key": "member_places_order", "a": "member", "b": "order",
  "a_card": "1", "b_card": "0..N", "verb": "places",
  "requirements": ["REQ-ORD-001"] }
```

`a_card` is how many `a` there are for one `b`; `b_card` is how many `b` for one `a`. Each is
`1`, `0..1`, `0..N` or `1..N`. The example reads: one member places zero or more orders, and
an order is placed by exactly one member. Ask the user about every optional or mandatory end
you are not sure of; "can an order exist without a member?" is a business question. A
relationship cites its requirements like an entity does.

Many-to-many relationships are fine at this stage. Leave them as they are.

Render, show the user the Conceptual tab, and ask them to confirm it. This is the stage a
customer can read, so it is the cheapest place to find a misunderstanding.
