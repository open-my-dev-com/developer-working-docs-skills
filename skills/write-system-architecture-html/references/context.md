# Step 3: context.json

The people and outside systems the system deals with, and what passes between them. Read it before you write or change `context.json`.

## 3. Context

`context.json`: the people and outside systems the system deals with, and what passes
between them. Each cites the requirement it comes from.

```json
{ "actors": [
    { "key": "member", "kind": "person", "name": "Member",
      "description": "Orders products, pays and follows the delivery.", "requirements": ["REQ-ORD-004"] },
    { "key": "payment", "kind": "system", "name": "Payment provider",
      "description": "Approves and refunds card payments.", "requirements": ["REQ-ORD-005"] } ],
  "flows": [ { "from": "member", "to": "system", "label": "Orders, payment" },
             { "from": "system", "to": "payment", "label": "Approval, refund" } ] }
```

`kind` is `person`, `team`, `organization` or `system`. `system` in a flow is the system
being designed.
