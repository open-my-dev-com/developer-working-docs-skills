# BP-ORD-004 Ship an order

[Business Processes](../../processes.md) · Draft

- Purpose: A confirmed order leaves the warehouse.
- Starts when: An order is confirmed.
- Ends with: The parcel is with the carrier.
- Participants: Warehouse team

```mermaid
flowchart LR
    subgraph warehouse["Warehouse team"]
        from0[/"BP-ORD-003 Pay for an order"/]
        list(["1. See which orders to pick"])
        pick["2. Pick and pack the products"]
        ship(["3. Hand the parcel to the carrier"])
    end
    list --> pick
    pick --> ship
    from0 --> list
```

## Steps

| # | Who | Step | By what means | Change | How it is done today | Then | Requirements |
|---|---|---|---|---|---|---|---|
| 1 | Warehouse team | **See which orders to pick** | New system | Changed | Reads the printed order sheet the shop staff bring over twice a day. | 2 | `REQ-ORD-006` |
| 2 | Warehouse team | **Pick and pack the products** | By hand | As today |  | 3 |  |
| 3 | Warehouse team | **Hand the parcel to the carrier** | By hand | As today |  |  |  |

## Waiting for confirmation

- `DEC-005` Is the return of a shipped order handled by the warehouse as well, and is it a process of its own? (Waiting on: Customer: purchasing team)
- 2. Pick and pack the products: `DEC-002` When the stock on the shelf is less than the order says, who tells the member, and is the rest of the order still shipped? (Waiting on: Customer: warehouse team, Customer: purchasing team)
- 2. Pick and pack the products: `DEC-003` When there is no packing material of the right size, is another size used or does the order wait? (Waiting on: Customer: warehouse team)
- 3. Hand the parcel to the carrier: `DEC-004` When the carrier does not issue a waybill number, what is done with the parcel and who follows up? (Waiting on: Customer: warehouse team)
