# The source files of the environment design

`scope.json`: one entry per area.

```json
{
  "accounts": { "state": "designed" },
  "domain": { "state": "elsewhere", "where": "The customer's IT team manages the domain and the certificate." },
  "licence": { "state": "not_applicable", "reason": "No paid product is used." }
}
```

The areas are `accounts`, `people`, `service_auth`, `network`, `domain`, `compute`, `data`,
`external`, `delivery`, `monitoring`, `workstation`, `licence`. An area that is designed
here needs at least one resource of that area (or, for `people`, the roles of
`access.json`; for `delivery`, the targets of `deploy.json`).

An area that will be designed here and has not been reached yet is
`{ "state": "pending" }`, with a `note` when there is something to say (what it waits
for, who will do it). The document shows it as waiting to be designed, and the design
cannot be confirmed while one is left. It is not for an area nobody has decided about:
whether an area is designed here at all is a question for the decision register, listed
under `decisions` of that area. Never mark an area `elsewhere` or `not_applicable` to get
a draft out.

`environments.json`: a list, in the order they are built up (development first).

```json
[
  { "key": "prod", "users": "Members, staff", "data": "Real data, including personal data.",
    "availability": "Always", "requirements": ["REQ-COM-001"] },
  { "key": "dev", "users": "Developers", "data": "Made-up data only.",
    "differs": "Smallest sizes, one zone, stopped at night.", "availability": "Weekdays 8:00 to 22:00" }
]
```

`key` is the key of the environment in the architecture; its name and purpose come from
there. `users` and `data` are required. `differs` says how it differs from production.

`types/<type>.json`: one checklist per resource type that is used.

```bash
# the Markdown source of the provider's page, saved first; nothing is taken from memory
python3 <skill-dir>/scripts/checklist.py from-doc db_instance.html.markdown --type aws_db_instance \
    --ref <address of the page> --version <provider version> --out docs/design/environment/source/types
python3 <skill-dir>/scripts/checklist.py show docs/design/environment/source/types/aws_db_instance.json
```

`from-doc` reads the "Argument Reference" of a Terraform provider's documentation page (any
provider: the pages have the same form) and writes every argument with whether it is
required, a condition under which it is required, the default the page states, its nested
fields, and a first marking of what is security-relevant. Then review it with the user:
correct the marking, and set `reviewed` (`by`, `on`). Use the version of the provider the
project uses; when the provider is upgraded, make the checklist again and answer what is
new.

For a platform or tool without such pages (a console-only service, an appliance, an
operating system, a procedure), write the checklist by hand from its own reference, in the
same form: `type`, `name`, `source` (`ref`, `version`, `on`), `reviewed`, and `arguments`
(each `key`, `required`, `about`, `default`, `security`, and `fields` for what comes in
rows). The source is always given; the renderer refuses a checklist without one.

`resources/<area>/<key>.json`: one file per resource that is created.

```json
{
  "key": "sg_app",
  "type": "aws_security_group",
  "area": "network",
  "title": "Security group: application",
  "outside": "Part of the network of the VPC; not drawn in the diagram.",
  "code": "network/sg.tf: aws_security_group.app",
  "defaults_agreed": { "by": "Lee", "on": "2026-12-09" },
  "args": {
    "name": { "value": "shop-${env}-api-sg", "basis": "Naming rule." },
    "description": { "value": "Shop API tasks", "basis": "Security standard, section 3.2." },
    "vpc_id": { "ref": "vpc", "attr": "id", "basis": "Belongs to the VPC of its environment." },
    "ingress": { "na": "The rules are resources of their own, so that groups naming each other can be created." },
    "egress": { "na": "As ingress." },
    "tags": { "value": { "Name": "shop-${env}-api-sg" } }
  }
}
```

and one of its rules, `resources/network/sgr_app_in_alb.json`:

```json
{
  "key": "sgr_app_in_alb", "type": "aws_vpc_security_group_ingress_rule", "area": "network",
  "title": "Rule: application from the load balancer", "outside": "Part of the network of the VPC.",
  "code": "network/sg_rules.tf: aws_vpc_security_group_ingress_rule.app_in_alb",
  "defaults_agreed": { "by": "Lee", "on": "2026-12-09" },
  "args": {
    "security_group_id": { "ref": "sg_app", "attr": "id", "basis": "The group the rule belongs to." },
    "referenced_security_group_id": { "ref": "sg_alb", "attr": "id", "basis": "Security standard, section 3.2: only the load balancer reaches the application." },
    "ip_protocol": { "value": "tcp", "basis": "Port of the application container." },
    "from_port": { "value": 8080, "basis": "Port of the application container." },
    "to_port": { "value": 8080, "basis": "Port of the application container." },
    "cidr_ipv4": { "na": "The rule names a security group." },
    "description": { "value": "From the load balancer", "basis": "Security standard, section 3.2." }
  }
}
```

- `type` is a checklist under `types/`. `area` is one of the twelve areas. `title` says
  what the resource is. `node` names the node of the architecture it realises; without one,
  `outside` says why it is built without being in the diagram.
- `environments` lists where it exists when that is not everywhere.
- `args` answers the arguments of the type, as "How an argument is answered" in SKILL.md says. In `values`, an
  environment given as `null` means the argument is not set there; an environment left out
  is not decided and must wait on a decision.
- A row of `rows` gives the fields of that argument (the checklist says which exist and
  which are required), its own `basis`, `requirements` or `decisions`, and `environments`
  when it does not hold everywhere. A field can itself be `{"ref": ..., "attr": ...}` or
  `{"refs": [...], "attr": ...}`. **Write every rule as its own row or its own resource**,
  with the smallest source and port that works; "everything inside the network" is a rule
  too and needs its reason. Where two resources would name each other (two security groups
  that allow each other), what connects them is a resource of its own.
- **Inside a value**, `${resource.attribute}` stands for an attribute of a resource of this
  design (`"image": "${ecr_api.repository_url}:${release}"`, a policy statement's
  `"Resource": "${secret_db.arn}"`), `${env}` for the key of the environment, and
  `${name}` for a token declared in `project.json`. Attribute names are those the tool's
  documentation gives ("Attribute Reference" of the provider page). Nothing else is left
  to be filled in: no `<...>`, no "see the architecture". A value that is not known waits
  on a decision instead.
- `depends_on` lists resources that must exist first although no argument refers to them
  (a service that needs the listener of its load balancer); the reason goes in `note`.
  `lifecycle` (`ignore_changes`, `prevent_destroy`, `create_before_destroy`) is given with
  its `basis` when the code and something else (a release pipeline, auto scaling) both
  change the same resource: say which one owns what.
- Policies and other structured values are written out in full as the value (the whole
  policy document, every statement), not described.
- `code` says where the infrastructure code creates the resource, as `root/file: address`
  (`network/subnets.tf: aws_subnet.app["a"]`). The address is the resource's own: when
  several are made from one block, it includes the instance key. The first folder is the
  code root the resource is created in. `"no_code": true` marks what code never creates.
- The document shows for each resource **which of its attributes others use**, and marks
  those used from another code root: these are the values that have to be passed between
  roots.
- `unit` on an answer, and `note` on an answer, a row or the resource, for what a reader
  needs to know (an accepted weakness, with who accepted it).

`access.json`:

```json
{
  "roles": [ { "key": "ops", "name": "Operator", "who": "Two named people, and the customer's IT team" } ],
  "rules": [ { "role": "ops", "environments": ["stg", "prod"], "can": "Release, change settings, restore",
               "how": "Single sign-on; the database only through the bastion session",
               "approval": "Production: approved change request", "requirements": ["REQ-COM-009"] } ]
}
```

Name roles, not people; who holds a role is in `who`. Without `environments` a rule holds
for all.

`build.json`: the steps in the order they are done, and the builds that were done.

```json
{
  "steps": [
    { "id": "B-070", "title": "Database", "does": "Log groups, subnet group, database.",
      "needs": ["B-030"], "by": "Operator", "root": "db",
      "code": "terraform -chdir=infra/db apply -var-file=../env/$ENV.tfvars",
      "check": "Encryption is on; the database has no public address; a backup exists the next morning." },
    { "id": "B-060", "title": "Payment provider", "does": "Register our addresses and store the merchant key.",
      "needs": ["B-040"], "by": "Operator",
      "steps": [
        { "where": "Provider's merchant console > Settings > Callback",
          "do": "Register the callback address of the environment.",
          "expect": "The console shows the address as verified." },
        { "where": "Provider's merchant console > Keys",
          "do": "Issue the key and put it straight into the place named in {payment.merchant_key}.",
          "expect": "The secret exists; the application starts without a credentials error." }
      ],
      "check": "A test payment of the sandbox goes through and is refunded." }
  ],
  "runs": [ { "environment": "dev", "date": "2026-12-08", "by": "Kim", "result": "partial", "note": "B-060 not done: waiting for the sandbox account." } ]
}
```

`render_spec.py docs/design/environment --next-id` gives the next id; ids step by ten.
`environments` limits a step to some environments.

A step is either **run by code** (`code` is the command, written out in full; `root` is the
code root it runs, which says which resources it creates) or **done by hand**, and a step
done by hand must list its operations in `steps`; the renderer refuses one that has
neither. A step by hand that creates resources of the design names them in `creates`.
**Every resource is created by exactly one step**, and the renderer refuses an order in
which a step needs a resource, or uses one in an operation, that a later step creates.
What cannot be made by the code that needs it (the place the tool keeps its state, the
first image, a value put into a secret) is a step by hand with its exact commands. Write the operations so that someone who has never built this
environment can follow them without asking:

- one operation per entry: `where` (the screen and menu path, or the host and directory),
  `do` (what is entered or run), `expect` (what is seen when it worked);
- a command is written out in full, in backticks;
- a value is not copied into the step: refer to the resource as `{resource}` or to one of its
  arguments as `{resource.argument}`, and the document shows its name. The value stays in one
  place, and the renderer refuses a reference that does not exist;
- a value the operator needs from what was built (an address, an ARN) is read by a command
  the step gives, never looked up "in the console somewhere"; a secret is generated and
  passed without being printed or typed into the command line, and the step says how;
- a command works as written every time it is run, also for the second environment and
  the tenth release (signing in, choosing the environment, initialising again);
- never a secret, only where it is put;
- what to do when the expected result does not appear, when that is not obvious.

Take menu paths and commands from the platform's current documentation or from the user
doing it, not from memory: consoles change.

`runs` records each time an environment was built by this procedure: `environment`,
`date`, `by`, `result` (`ok` or `partial`) and a `note`. A build that needed something the
steps do not say means the steps are corrected first.

`deploy.json`:

```json
{
  "targets": [
    { "key": "api", "name": "Shop API", "how": "The pipeline builds an image from a tagged commit and replaces the tasks one by one.",
      "window": "Production: weekdays 10:00 to 16:00", "approval": "Production: the customer's IT team",
      "steps": ["Release the tag to staging.", "Run the smoke test.", "Release the same image to production."],
      "check": "Health check on every task; error rate not above the hour before.",
      "rollback": ["Release the previous image again."] }
  ],
  "releases": [
    { "version": "1.4.0", "date": "2026-12-08", "environment": "prod", "what": "Order change.",
      "requirements": ["REQ-ADM-004"], "by": "Kim", "result": "ok" }
  ]
}
```

`rollback` says what is run to take a release back: the command in backticks, or the build
step whose command is run again (`B-110`). The operation scenarios show these lines as the
steps of their response, with the command of a named build step written out, so a
sentence such as "release the previous image again" alone leaves the person on duty
without the command; the renderer warns about it in a draft and refuses it in a confirmed
design. When nothing is run by command (it is done in the console of a service, or the
release cannot be taken back), write the lines as they are done and give the reason in
`"no_command"` of the target.

`releases` is the record of what went where: add an entry for every release, with `result`
`ok`, `partial` or `rolled_back` and a `note` when it did not go as planned. It is a
record; do not rewrite past entries.

`project.json`: `title`, `lang`, `summary`, `naming` (`rule`, `example`, and `basis` or
`decisions`), `status` (`draft` or `confirmed` with `confirmed_by` and `confirmed_on`),
`history` (`date`, `summary`, `by`: one entry per change after the design was first
shown), `architecture_root`, `requirements_root`, `decisions_root` only when those are not
under `docs/`, and, when the infrastructure is code, `code` and `tokens`. `environments.how` also says how the values of this design become
variables (the naming rule, which file holds them), how a resource that exists only in
some environments is switched, how an argument that still waits on a decision is written
(a variable without a value, so that nothing is built on a guess), and that an argument
the design does not list is not written in the code:

```json
"code": {
  "tool": "Terraform", "version": "<the version used>", "root": "infra",
  "version_basis": "<where the version was read and on which day, and how the code fixes it>",
  "providers": [ { "name": "hashicorp/aws", "version": "<the version the checklists were read from>",
                   "settings": { "region": "ap-northeast-1" } } ],
  "state": { "how": "S3 backend in the account of the environment, one state per code root.",
             "items": [ { "name": "Bucket", "value": "shop-dev-tfstate- followed by the account id; made by hand in B-020." },
                        { "name": "Settings", "value": "encrypt = true, use_lockfile = true." } ],
             "basis": "..." },
  "environments": { "how": "One folder per environment under infra/env.",
                    "items": [ { "name": "Value that differs between environments", "value": "A variable named by resource key and argument." },
                               { "name": "Resource of some environments only", "value": "count from var.env; its address ends in [0]." } ],
                    "command": "terraform -chdir=infra/network apply -var-file=../env/$ENV/network.tfvars", "basis": "..." },
  "accounts": { "how": "One account per environment; CLI profile shop-dev, shop-stg, shop-prod.", "basis": "..." },
  "between_roots": { "how": "terraform_remote_state on the same bucket; one output per attribute used elsewhere.", "basis": "..." },
  "roots": [ { "key": "network", "title": "VPC, subnets, routing, security groups" }, { "key": "db", "title": "Database" } ]
},
"tokens": { "release": { "how": "The image tag of the release; given as the variable image_tag.", "basis": "Release procedure." } }
```

All of `tool`, `version`, `root`, `providers`, `state`, `environments`, `accounts` and
`roots` are required as soon as one resource has `code`; `between_roots` as soon as a
resource uses one of another root. Ask the user for each: these are decisions of the team
(and often of the customer), not defaults. The versions are read from the tool's and the
provider's release pages on the day, never from memory, and the provider version is the one
the checklists were read from. `version_basis` says where and when the version of the tool
was read and how the code fixes it; it is shown under the tool.
