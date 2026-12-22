# BP-MEM-001 Sign up

[Business Processes](../../processes.md) · Confirmed (Lee 2026-12-12)

- Purpose: A visitor becomes a member who can order.
- Starts when: A visitor chooses to sign up.
- Ends with: An active member account exists.
- Participants: Member, Shop system

```mermaid
flowchart LR
    subgraph member["Member"]
        enter(["1. Enter email address and password"])
        confirm["5. Open the link in the email"]
    end
    subgraph shop["Shop system"]
        check{"2. Is the email address already used?"}
        reject["3. Say that the address is already registered"]
        mail["4. Send a confirmation email"]
        done(["6. Activate the account"])
    end
    enter --> check
    check -->|"used"| reject
    check -->|"free"| mail
    reject --> enter
    mail --> confirm
    confirm --> done
```

## Steps

| # | Who | Step | By what means | Change | How it is done today | Then | Requirements |
|---|---|---|---|---|---|---|---|
| 1 | Member | **Enter email address and password** | New system | New |  | 2 | `REQ-MEM-001` |
| 2 | Shop system | **Is the email address already used?** | New system | New |  | used: 3, free: 4 | `REQ-MEM-001` |
| 3 | Shop system | **Say that the address is already registered** | New system | New |  | 1 | `REQ-MEM-001` |
| 4 | Shop system | **Send a confirmation email** | Email | New |  | 5 | `REQ-MEM-001` |
| 5 | Member | **Open the link in the email** | Email | New |  | 6 | `REQ-MEM-001` |
| 6 | Shop system | **Activate the account** | New system | New |  |  | `REQ-MEM-001` |
