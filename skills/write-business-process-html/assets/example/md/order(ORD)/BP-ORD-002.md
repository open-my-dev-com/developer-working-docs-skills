# BP-ORD-002 Cancel an order

[Business Processes](../../processes.md) · Confirmed (Lee 2026-12-12)

- Purpose: A member takes back an order before it is prepared.
- Starts when: A member asks to cancel an order.
- Ends with: The order is cancelled and refunded, or the member knows why it cannot be.
- Participants: Member, Shop system, Payment gateway

```mermaid
flowchart LR
    subgraph member["Member"]
        ask(["1. Ask to cancel the order"])
    end
    subgraph shop["Shop system"]
        time{"2. Within 1 hour of payment?"}
        cancel["3. Cancel the order"]
        tell(["5. Tell the member the order is cancelled"])
        refuse(["6. Say that the order can no longer be cancelled"])
    end
    subgraph payment["Payment gateway"]
        refund["4. Refund the payment"]
    end
    ask --> time
    time -->|"yes"| cancel
    time -->|"no"| refuse
    cancel --> refund
    refund --> tell
```

## Steps

| # | Who | Step | By what means | Change | How it is done today | Then | Requirements |
|---|---|---|---|---|---|---|---|
| 1 | Member | **Ask to cancel the order** | New system | Changed | Phones the shop. | 2 | `REQ-ORD-001` |
| 2 | Shop system | **Within 1 hour of payment?** | New system | New |  | yes: 3, no: 6 | `REQ-ORD-001` |
| 3 | Shop system | **Cancel the order** | New system | Changed | The staff delete the rows from the spreadsheet. | 4 | `REQ-ORD-001` |
| 4 | Payment gateway | **Refund the payment** | External system | Changed | The staff transfer the money back by hand. | 5 | `REQ-ORD-001` |
| 5 | Shop system | **Tell the member the order is cancelled** | Email | New |  |  | `REQ-ORD-001` |
| 6 | Shop system | **Say that the order can no longer be cancelled** | New system | New |  |  | `REQ-ORD-001` |
