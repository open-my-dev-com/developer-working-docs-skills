# BP-ORD-003 Pay for an order

[Business Processes](../../processes.md) · Confirmed (Lee 2026-12-12)

- Purpose: An accepted order is paid and becomes a confirmed order.
- Starts when: An order is waiting for payment.
- Ends with: The order is confirmed and the member is told, or the member can try another way to pay.
- Participants: Member, Shop staff, Shop system, Payment gateway

```mermaid
flowchart LR
    subgraph member["Member"]
        from0[/"BP-ORD-001 Accept an order"/]
        method(["1. Choose how to pay and enter the details"])
    end
    subgraph shop["Shop system"]
        declined["3. Show why the payment failed"]
        confirm(["5. Confirm the order and email the member"])
        to0[/"BP-ORD-004 Ship an order"/]
    end
    subgraph payment["Payment gateway"]
        auth{"2. Is the payment approved?"}
    end
    method --> auth
    auth -->|"approved"| confirm
    auth -->|"declined"| declined
    declined --> method
    from0 --> method
    confirm --> to0
```

## Steps

| # | Who | Step | By what means | Change | How it is done today | Then | Requirements |
|---|---|---|---|---|---|---|---|
| 1 | Member | **Choose how to pay and enter the details** | New system | Changed | Transfers the money to the shop's bank account. | 2 | `REQ-ORD-005` |
| 2 | Payment gateway | **Is the payment approved?** | External system | Changed | The staff check the bank account the next morning and match transfers to orders by name. | approved: 5, declined: 3 | `REQ-ORD-005` |
| 3 | Shop system | **Show why the payment failed** | New system | New |  | 1 | `REQ-ORD-005` |
| 4 | Shop staff | **Type the order into the order spreadsheet** | Spreadsheet | Removed | One row per product in Orders.xlsx, then the sheet is printed for the warehouse. | 5 | `REQ-ORD-004` |
| 5 | Shop system | **Confirm the order and email the member** | New system | New |  | → BP-ORD-004 | `REQ-ORD-005` |
