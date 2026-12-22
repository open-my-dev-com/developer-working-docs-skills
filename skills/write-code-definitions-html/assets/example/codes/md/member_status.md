# Member status (`member_status`)

Whether a member can still log in and order.

- Nature: State
- Related functions: Member (MEM), Order (ORD)
- Status: Draft
- Basis: Defined by: Example data (written for this example)

## Values

| # | Code | Name | Meaning | State |
|---|---|---|---|---|
| 1 | `ACTIVE` | Active | The member can log in and order. | In use |
| 2 | `WITHDRAWN` | Withdrawn | The member left; logging in and ordering are refused. | In use |
| 3 | `DORMANT` | Dormant | The member had not logged in for a year and had to confirm the e-mail address again. (Retired on 2026-12-11)<br>Members are no longer made dormant; members that were dormant keep the value until they log in. | Retired |

## Allowed changes

| From | To | When |
|---|---|---|
| (start) | Active `ACTIVE` | The member signs up. |
| Active `ACTIVE` | Withdrawn `WITHDRAWN` | The member withdraws. |

A change that is not listed here is not allowed.

## Used in

- Database design: Member (member): Status (status)
