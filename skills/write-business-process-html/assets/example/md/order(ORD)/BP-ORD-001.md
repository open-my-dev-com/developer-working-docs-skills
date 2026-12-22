# BP-ORD-001 Accept an order

[Business Processes](../../processes.md) · Draft

- Purpose: What a member wants to buy is recorded as an order waiting for payment.
- Starts when: A member decides to buy what is in the cart.
- Ends with: An order waiting for payment exists, or the member knows why it could not be accepted.
- Participants: Member, Shop system

```mermaid
flowchart LR
    subgraph member["Member"]
        choose(["1. Choose products and a delivery address"])
    end
    subgraph shop["Shop system"]
        stock{"2. Is everything in stock?"}
        short["3. Show which products are short"]
        save{"4. Was the order recorded?"}
        failed(["5. Say the order was not accepted and keep the cart"])
        accepted(["6. Show the order as waiting for payment"])
        to0[/"BP-ORD-003 Pay for an order"/]
    end
    choose --> stock
    stock -->|"short"| short
    stock -->|"yes"| save
    short --> choose
    save -->|"yes"| accepted
    save -->|"failed"| failed
    accepted --> to0
```

## Steps

| # | Who | Step | By what means | Change | How it is done today | Then | Requirements |
|---|---|---|---|---|---|---|---|
| 1 | Member | **Choose products and a delivery address** | New system | Changed | Phones the shop and tells the staff what to send where. | 2 | `REQ-ORD-004` |
| 2 | Shop system | **Is everything in stock?** | New system | Changed | The staff look the stock up in a spreadsheet while the member waits on the phone. | short: 3, yes: 4 | `REQ-ORD-004` |
| 3 | Shop system | **Show which products are short** | New system | New |  | 1 | `REQ-ORD-004` |
| 4 | Shop system | **Was the order recorded?** | New system | New |  | yes: 6, failed: 5 | `REQ-ORD-004` |
| 5 | Shop system | **Say the order was not accepted and keep the cart (Proposed)** | New system | New |  |  |  |
| 6 | Shop system | **Show the order as waiting for payment** | New system | New |  | → BP-ORD-003 | `REQ-ORD-004` |
