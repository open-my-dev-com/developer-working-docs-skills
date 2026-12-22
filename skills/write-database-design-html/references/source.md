# The source files of the database design

## Entity file

```json
{
  "key": "order",
  "name": "Order",
  "kind": "transaction",
  "definition": "One purchase by a member, delivered to one address.",
  "requirements": ["REQ-ORD-001", "REQ-ORD-002"],
  "attributes": [
    { "key": "order_no", "name": "Order number", "type": "identifier", "identifier": true },
    { "key": "member_id", "name": "Member ID", "type": "identifier", "required": true,
      "references": { "entity": "member", "attribute": "member_id" } },
    { "key": "status", "name": "Status", "type": "code", "required": true,
      "code_set": "order_status" }
  ],
  "alternate_keys": [],
  "normalization": { "form": "3NF", "dependencies": [], "steps": [] },
  "physical": {
    "table": "orders",
    "columns": [
      { "attribute": "order_no", "name": "order_no", "type": "bigint", "nullable": false,
        "options": "GENERATED ALWAYS AS IDENTITY" },
      { "attribute": "member_id", "name": "member_id", "type": "bigint", "nullable": false },
      { "attribute": "status", "name": "status", "type": "char(1)", "nullable": false, "default": "'P'" }
    ],
    "indexes": [ { "name": "ix_orders_member", "columns": ["member_id"],
                   "reason": "A member's order history is listed by member." } ]
  }
}
```

The file is named after the key, `order.json`, and sits in its area folder. Keys are
lowercase letters, digits and underscores, and do not change once other files refer to them.
`attributes` appears with the logical stage and `physical` with the physical stage.

An attribute of type `code` names its code set in `code_set` (a key under
`docs/design/codes/source/sets/`) and never lists the values itself. The column default and
any check in `physical` use the code of the set, or its stored value when the set gives one,
and the column is as long as the longest of them.
