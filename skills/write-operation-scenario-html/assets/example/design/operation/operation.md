# Online shop: operation scenarios

The situations of running the shop that were agreed to be worth writing down: what is done when something fails, when security is at stake, and what is done regularly.

- Status: In progress
- Operates: Online shop: environment design (prod)

## Scenarios

### Failure

| ID | Scenario | Grade | Impact | Concerns | Status |
|---|---|---|---|---|---|
| [S-01](scenario/S-01/S-01.md) | **The version just released returns errors**<br>The tasks run and are healthy, but the new version fails on requests. | Grade 1 | Orders fail or are slow from the release on. | Service: API, Task definition: API, Image repository: API | confirmed |
| [S-02](scenario/S-02/S-02.md) | **The API tasks stop or do not become healthy**<br>Fewer healthy tasks than wanted although the database is up: the task cannot start (image, secret, permission) or keeps dying (memory, health check). | Grade 1 | Orders fail while no task is healthy; they are slow while one is. | Service: API, Container cluster, Load balancer, Target group: API, Listener: HTTPS, Log group: API, Role: task start, Role: API, Permissions: task start, Permissions: API, Secret: database password of the application, Secret: merchant key of the payment provider | confirmed |
| [S-03](scenario/S-03/S-03.md) | **The production database does not answer**<br>The database instance is down or is failing over to its standby. | Grade 1 | Ordering, paying and browsing all fail. | Shop database, Database subnet group, Log group: database log, Log group: database upgrade log | confirmed |
| [S-04](scenario/S-04/S-04.md) | **The production database is lost or its data is damaged**<br>The instance cannot be brought back, or data was deleted or overwritten by mistake or by an attack. | Grade 1 | The shop is down or shows wrong data until the restore is done; everything written after the chosen time is lost. | Shop database | draft; Decisions it waits on: DEC-068, DEC-070 |
| [S-05](scenario/S-05/S-05.md) | **The database storage has reached its limit**<br>The storage grew to the maximum the design allows. | Grade 2 | Soon: writes fail, so no orders. Reading still works. | Shop database | confirmed |
| [S-06](scenario/S-06/S-06.md) | **The payment provider cannot be reached**<br>The provider has an outage, or refuses us: our address is not on its list any more, or the key is not valid. | Grade 1 | Members can browse and fill the basket but cannot pay. | Rule: application out by HTTPS | confirmed |
| [S-07](scenario/S-07/S-07.md) | **An alert does not reach anybody**<br>The path from an alarm to the operator on duty is broken: the subscription, the mailbox or the on-call tool. | Grade 2 | Nothing for members now; the next failure is noticed late. | Alert topic, Alert subscription: operators, Alarm: API errors, Alarm: database storage | confirmed |
| [S-08](scenario/S-08/S-08.md) | **A change to the infrastructure broke production**<br>A run of the infrastructure code changed the network, a rule or a setting so that parts cannot reach each other. | Grade 1 | Depends on the change: from one function to the whole shop. | VPC, Internet gateway, Route table: public, Route table: private, Public subnet a, Public subnet c, Application subnet a, Application subnet c, Database subnet a, Database subnet c, Route association: pub a, Route association: pub c, Route association: app a, Route association: app c, Route association: db a, Route association: db c, Security group: load balancer, Security group: application, Security group: database, Rule: HTTPS into the load balancer, Rule: load balancer to the application, Rule: application from the load balancer, Rule: application to the database, Rule: database from the application | confirmed |
| S-11 | **Zone a fails, with the NAT gateway in it**<br>The availability zone of the only NAT gateway is down. | Grade 1 | Payments fail until zone a is back; browsing works from zone c. | NAT gateway, Address of the NAT gateway | not prepared for: A second NAT gateway was not built for cost (environment design, note of the NAT gateway). (Lee 2026-12-05) |
| S-20 | **The certificate expires**<br> |  |  | Listener: HTTPS | candidate: The customer's IT team renews it. What do members see when it is forgotten, and would we notice before they do? (Kim 2026-12-10) |

### Security incident

| ID | Scenario | Grade | Impact | Concerns | Status |
|---|---|---|---|---|---|
| [S-09](scenario/S-09/S-09.md) | **Personal data may have leaked**<br>Somebody read data of members who should not have: through the application, the database or a copy. | Grade 1 | Members are harmed; the customer must report it within a legal time limit. | Shop database, Log group: API, Log group: database log | draft; Decisions it waits on: DEC-071 |
| [S-10](scenario/S-10/S-10.md) | **A key, a password or an operator's account may be in other hands**<br>A credential of production is known to somebody who should not have it. | Grade 1 | Whoever has it can read or change what the credential allows, until it is shut out. | Secret: database password of the application, Secret: merchant key of the payment provider, Role: task start, Role: API | confirmed |

### Routine work

| ID | Scenario | When | For | Concerns | Status |
|---|---|---|---|---|---|
| [S-13](scenario/S-13/S-13.md) | **Check that the database can be restored to now**<br>That no backup exists is found out at the moment a restore is needed. | Every Monday | S-04 |  | confirmed |
| [S-14](scenario/S-14/S-14.md) | **Try the restore of the database**<br>Nobody knows whether the restore works, how long it takes, or whether it meets the objective. | Every six months, and before the first release to production | S-04 |  | draft; Decisions it waits on: DEC-070 |
| [S-15](scenario/S-15/S-15.md) | **Test that an alert reaches somebody**<br>A broken alert path is found only when a real failure is noticed late. | On the first working day of the month | S-07 |  | confirmed |
| [S-16](scenario/S-16/S-16.md) | **Change the database password of the application**<br>A password that leaked unnoticed stays valid without limit. | Every 90 days | S-10 |  | draft; Decisions it waits on: DEC-068 |
| [S-17](scenario/S-17/S-17.md) | **Change the merchant key of the payment provider**<br>A key somebody took along stays valid. | Once a year, and when somebody who knew it leaves | S-10 |  | confirmed |
| [S-18](scenario/S-18/S-18.md) | **Review who can get into production**<br>People who left, or changed their job, keep their access to production. | Every quarter, and when somebody leaves the team | S-10 |  | confirmed |
| S-19 | **Raise the minor version of the production database**<br> |  |  | Shop database | candidate: Production does not upgrade by itself (environment design, `auto_minor_version_upgrade`). Is it done regularly, and what happens if it is not? (Kim 2026-12-10) |

## Finding the cause

Start here. Find what was noticed, and go through the scenarios it can mean: the checks only look, they change nothing. The scenario whose checks all pass is the cause; open its document. Nothing is repaired before that.

### Alarm: API errors / A member or the customer reports that the shop does not work

- **S-01 The version just released returns errors**: Time of the last release: `git log -1 --format=%cI infra/env/prod/app.tfvars`, and time the alarm fired: `aws cloudwatch describe-alarm-history --alarm-name shop-prod-api-5xx --history-item-type StateUpdate --max-items 1 --query 'AlarmHistoryItems[0].Timestamp'` ⇒ The alarm fired 0 to 30 minutes after the release; `aws elbv2 describe-target-health --target-group-arn $(terraform -chdir=infra/app output -raw tg_api_arn) --query 'TargetHealthDescriptions[].TargetHealth.State'` ⇒ All `healthy` (otherwise it is S-02); `aws rds describe-db-instances --db-instance-identifier shop-prod-db --query 'DBInstances[0].DBInstanceStatus' --output text` ⇒ `available` (otherwise it is S-03); `aws logs tail /shop/prod/api --since 15m --filter-pattern connection | wc -l` ⇒ `0` (otherwise it is S-03)
- **S-02 The API tasks stop or do not become healthy**: `aws elbv2 describe-target-health --target-group-arn $(terraform -chdir=infra/app output -raw tg_api_arn) --query 'TargetHealthDescriptions[].TargetHealth.State'` ⇒ Fewer than two `healthy`; `aws rds describe-db-instances --db-instance-identifier shop-prod-db --query 'DBInstances[0].DBInstanceStatus' --output text` ⇒ `available` (otherwise it is S-03)
- **S-03 The production database does not answer**: `aws logs tail /shop/prod/api --since 15m --filter-pattern connection | wc -l` ⇒ More than `0`; `aws rds describe-events --source-identifier shop-prod-db --source-type db-instance --duration 30 --query 'Events[].Message'` ⇒ A message about a failover, a restart or a failure, or the state of the instance is not `available`
- **S-06 The payment provider cannot be reached**: `aws logs tail /shop/prod/api --since 15m --filter-pattern payment | wc -l` ⇒ More than `0`; `aws logs tail /shop/prod/api --since 15m --filter-pattern connection | wc -l` ⇒ `0` (otherwise it is S-03); `aws elbv2 describe-target-health --target-group-arn $(terraform -chdir=infra/app output -raw tg_api_arn) --query 'TargetHealthDescriptions[].TargetHealth.State'` ⇒ All `healthy` (otherwise it is S-02)
- **S-08 A change to the infrastructure broke production**: `git log -1 --since='2 hours ago' --format='%h %cI %s' -- infra/network infra/db infra/app infra/secrets` ⇒ A commit is listed, and its time is before the alarm fired; The operator who ran the code ⇒ Confirms that the build step was run for production

### S-03 does not end: the instance does not come back / The customer reports missing or wrong orders

- **S-04 The production database is lost or its data is damaged**: The lead, with the customer's IT team: is the loss or the damage real, and from what time on? ⇒ Both agree, and a time in UTC is written in the record; `aws rds describe-db-instances --db-instance-identifier shop-prod-db --query 'DBInstances[0].LatestRestorableTime'` ⇒ Later than the chosen time

### Alarm: database storage

- **S-05 The database storage has reached its limit**: `aws rds describe-db-instances --db-instance-identifier shop-prod-db --query 'DBInstances[0].[AllocatedStorage,MaxAllocatedStorage]'` ⇒ The two numbers are equal. If the first is smaller, the platform is still enlarging the storage: nothing to do, look again in an hour

### The monthly alert test fails / A failure was reported by a person before any alert came

- **S-07 An alert does not reach anybody**: Operators' mailbox: is there a mail of the alarm for the time in question? ⇒ No mail, or a mail but no call from the on-call tool

### Somebody outside shows data of members / The customer or a member reports misuse of their data

- **S-09 Personal data may have leaked**: The data that was shown: do name, mail address and order number match a member in the database? Two people look, the lead and one operator. ⇒ At least one record matches

### A sign-in or a change nobody of the team made / A laptop of an operator is lost, or a secret shows up in a repository, a chat or a log

- **S-10 A key, a password or an operator's account may be in other hands**: Which credential, and since when it may be known: asked from whoever noticed it ⇒ The credential is named; a suspicion is enough, proof is not needed

- No scenario is confirmed: 15 minutes after the first check, Developer on call. Declare an incident. Until a scenario is confirmed nothing is restarted, taken back or changed; only the lead may decide otherwise, and the decision goes into the record with its reason.

## Organisation

### Roles

- **Incident lead** (leads an incident): The operator on duty; Lee when the grade is 1. Decides what is done next, names who does it, keeps the record. Does not work on the fix.
- **Operator**: Two named people of the development team, one on duty per week. Does the routine work and the steps of the procedures.
- **Developer on call**: The development team, one per week. Finds the cause in the application when the procedures do not explain it.
- **Contact**: Kim; the incident lead while the grade is 2 or 3. Tells the customer and writes the notices; nobody else does.
- **Customer's IT team**: The contact named in the operation contract. Decides what members are told, and owns the account, the domain and the certificate.

### Severity grades

- **Grade 1**: Members cannot order or pay, or personal data may have leaked. An incident lead is named at once; everybody needed is called. Customer every 30 minutes
- **Grade 2**: A part of the shop fails or is slow, but orders go through. The operator on duty works on it the same day. Customer once, when it is over
- **Grade 3**: Members notice nothing (a standby took over, an alarm in staging). Looked at on the next working day. In the monthly report

### When an incident is declared

- An alarm of production fired and the first check of its signal does not explain it within 10 minutes.
- Two or more people are working on the same problem.
- The customer or a member reports that ordering or paying fails.
- Anything that looks like a security incident, whatever its size.

### Who is called

1. Operator: At once, by the alarm mail to the operators' mailbox. The on-call tool reads the mailbox and calls the operator on duty.
2. Developer on call: When a signal or a procedure says so, or after 30 minutes without a cause. Phone, number in the on-call tool
3. Incident lead: At grade 1, at once: Lee takes over the lead. Phone; the hand-over is said aloud and written into the record
4. Customer's IT team: At grade 1 within 15 minutes of the declaration. Phone to the contact of the contract, then mail

### Who is told

- Customer's IT team: As the grade says. Mail with: what members see, since when, what is being done, next message at. (Contact)
- Members: When the customer's IT team decides. Notice on the shop; the customer's IT team publishes it, we draft it. (Customer's IT team)
- Our own team: From the declaration until it is over. The incident channel of the team chat; decisions only, the working notes go into the record. (Incident lead)

### Handing over

- The lead is handed over explicitly: the new lead says that they have it.
- After four hours the lead and the operator are relieved.

### Evidence that is kept

- Requests the API handled: Log group: API (logs_api), kept one year. Exported for the suspected time before anything is changed.
- Statements and sign-ins of the database: Log group: database log (logs_db_postgresql), kept one year. Exported in the same way.
- Who did what in the account: The account activity record of the customer's cloud team. Requested from them; we cannot change it.
- The exports themselves: Not decided. Waits on the customer's rule.

### Who must be told in a security incident

- Customer's IT team: 15 minutes from the confirmation, Incident lead, Phone, then mail with what is known. (Operation contract, clause 9.)
- The authority for personal data, and the members affected: not decided, Customer's IT team, The customer reports; we supply the facts. (DEC-071)

## Not talked about yet

What the environment design suggests asking about and no scenario mentions. Suggestions, not obligations: the user decides which become scenarios.

- What happens when one of these fails or is changed wrongly? Is it worth a scenario?: bucket, bucket_pab, bucket_sse

## Decisions needed

- DEC-068 How an operator reaches the database: The database is reachable from the application only. How does an operator reach it to create the application user and for maintenance: a bastion, a session through the customer's network, or a one-off task? Whatever is chosen is added to this design as resources. (Waiting on: Customer: security team)
- DEC-070 How fast the database must be back: After a loss of the production database: how long may the shop be down, and how many minutes of orders may be lost? The requirements give the backup, not these two. (Waiting on: Customer: IT team)
- DEC-071 Whom to tell about a leak of personal data, and by when: Which authority and which people must be told about a leak of personal data, within what time, and who on the customer's side does it? We need the rule of the customer's legal team, not our memory of the law. (Waiting on: Customer: legal team)
- DEC-072 Who is on call at night: Is somebody called at night and at weekends, or does an alarm wait until the next working day? Production must be available 99.5% of the month. (Waiting on: Customer: IT team)
- DEC-073 Where evidence is kept: Where are log exports kept during a security incident so that the team itself cannot change or delete them? (Waiting on: Customer: security team)

## History

- 2026-12-10 First version. (Kim)
