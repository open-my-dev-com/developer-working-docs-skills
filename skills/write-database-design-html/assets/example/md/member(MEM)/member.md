# Member

`member` · MEM · Master · [Database Design](../../database.md)

A person who has signed up and can order.

Requirements: REQ-MEM-001, REQ-MEM-002

## Logical design

| # | Attribute | Key | Type | Required | Refers to | Definition |
|---|---|---|---|---|---|---|
| 1 | Member ID `member_id` | PK | Identifier | ● |  | Issued at sign-up; never reused. |
| 2 | Email address `email` | AK | Text(254) | ● |  | Used to log in.<br>REQ-MEM-001 |
| 3 | Password hash `password_hash` |  | Text(255) | ● |  | The result of a one-way hash; the password itself is never stored.<br>REQ-COM-002 |
| 4 | Name `name` |  | Text(100) | ● |  | The name the member gave at sign-up, shown on orders.<br>REQ-MEM-001 |
| 5 | Status `status` |  | Code | ● |  | Whether the member can still log in and order.<br>Member status (member_status): `ACTIVE` Active, `WITHDRAWN` Withdrawn, `DORMANT` Dormant (retired)<br>REQ-MEM-002 |
| 6 | Joined at `joined_at` |  | Date and time | ● |  | When sign-up was completed.<br>REQ-MEM-001 |
| 7 | Withdrawn at `withdrawn_at` |  | Date and time |  |  | Empty while the member is active. Order records are kept after withdrawal; see REQ-MEM-002.<br>REQ-MEM-002 |

Alternate keys (AK): Email address

### Normalization: BCNF

- Member ID → Email address, Password hash, Name, Status, Joined at, Withdrawn at
- Email address → Member ID

## Physical design: `members`

| # | Column | Logical name | Type | Null | Default | Key | Comment |
|---|---|---|---|---|---|---|---|
| 1 | `member_id` | Member ID | `bigint` GENERATED ALWAYS AS IDENTITY | NOT NULL |  | PK |  |
| 2 | `email` | Email address | `varchar(254)` | NOT NULL |  | AK |  |
| 3 | `password_hash` | Password hash | `varchar(255)` | NOT NULL |  |  |  |
| 4 | `name` | Name | `varchar(100)` | NOT NULL |  |  |  |
| 5 | `status` | Status | `varchar(10)` | NOT NULL | `'ACTIVE'` |  |  |
| 6 | `joined_at` | Joined at | `timestamptz` | NOT NULL | `now()` |  |  |
| 7 | `withdrawn_at` | Withdrawn at | `timestamptz` |  |  |  |  |

- Index `ix_members_status` (status): The administrator list filters members by status.

```sql
CREATE TABLE members (
    member_id bigint NOT NULL GENERATED ALWAYS AS IDENTITY,
    email varchar(254) NOT NULL,
    password_hash varchar(255) NOT NULL,
    name varchar(100) NOT NULL,
    status varchar(10) DEFAULT 'ACTIVE' NOT NULL,
    joined_at timestamptz DEFAULT now() NOT NULL,
    withdrawn_at timestamptz NULL,
    CONSTRAINT pk_members PRIMARY KEY (member_id),
    CONSTRAINT uk_members_1 UNIQUE (email)
);
CREATE INDEX ix_members_status ON members (status);
COMMENT ON TABLE members IS 'Member';
COMMENT ON COLUMN members.member_id IS 'Member ID';
COMMENT ON COLUMN members.email IS 'Email address';
COMMENT ON COLUMN members.password_hash IS 'Password hash';
COMMENT ON COLUMN members.name IS 'Name';
COMMENT ON COLUMN members.status IS 'Status';
COMMENT ON COLUMN members.joined_at IS 'Joined at';
COMMENT ON COLUMN members.withdrawn_at IS 'Withdrawn at';
```
