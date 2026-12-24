# What to ask, area by area

Go through every area with the user, in this order, one area at a time. For each question
the answer is a setting with its basis, a row of a list with its basis, "not applicable"
with the reason, or an entry in the decision register. Do not answer a question yourself
because the usual answer is obvious; say what you would recommend and why, and let the
user decide. Ask first whether the customer has a rule for the area (a security standard,
a naming standard, an account rule): where one exists, the answers come from it and its
section is the basis.

These questions are the reminder of what an area contains: they tell you which resources to
look for and what about them matters. They are not the checklist. For every resource you
find, the checklist of its type (`types/<type>.json`, read from the documentation) lists
the arguments to go through one by one.

The questions name things in general terms. Use the terms of the platform the architecture
chose (a "security group" on one platform is a "network security group" or a "firewall
rule" on another), and look up what that platform lets you set, in its current
documentation, so that nothing it requires is left unasked.

Contents: naming, accounts and organisation, accounts of people, authentication between
systems, network, domains and certificates, servers and middleware, data stores, external
services, build and release tooling, monitoring and logs, developers' working environment,
licences and contracts.

## Contents

- Before any area: naming
- Accounts and organisation (`accounts`)
- Accounts of people (`people`)
- Authentication between systems (`service_auth`)
- Network (`network`)
- Domains and certificates (`domain`)
- Servers and middleware (`compute`)
- Data stores (`data`)
- External services (`external`)
- Build and release tooling (`delivery`)
- Monitoring and logs (`monitoring`)
- Developers' working environment (`workstation`)
- Licences and contracts (`licence`)
- How the code is set up (when the infrastructure is code)

## Before any area: naming

- Is there a naming standard? If not: the pattern for names, what marks the environment,
  what marks the kind of resource, allowed characters and length.
- Tags or labels every resource carries (owner, system, environment, cost centre), and
  their values.

From then on, **every resource gets its name per environment written down** as a setting.

## Accounts and organisation (`accounts`)

- Which accounts, subscriptions or projects exist, and which environment is in which.
- Who owns each, who pays, who is the contact for the provider.
- How they are separated and what is shared between them (network, registry, logs).
- Protection of the account itself: the root or owner identity, its two-step sign-in, who
  holds it, limits and budgets with their alerts.
- Regions that may be used, and regions that are blocked.

## Accounts of people (`people`)

- How a person gets an account: who asks, who approves, who creates, how fast.
- How it is taken away, and how soon after someone leaves.
- Sign-in: single sign-on or local accounts, two-step sign-in, password rules, session
  length.
- Groups or roles a person can be given, what each may do in each environment, and who may
  give them (this becomes `access.json`).
- Shared accounts: any, and why.
- Emergency access: who may use it, how it is opened, how its use is recorded.
- How often accounts and permissions are reviewed, and by whom.

## Authentication between systems (`service_auth`)

For every workload and every tool that acts on its own (application, pipeline, batch,
monitoring):

- The identity it runs as: name of the role or service account, per environment.
- **Every permission it has**: allowed action, on which resources, and why. One row each.
- What may assume or use that identity.
- Keys, tokens, certificates: where each is kept, who can read it, how and how often it is
  replaced, what happens when it leaks.
- Encryption keys: which key encrypts what, who may use it, rotation.

## Network (`network`)

- Address range of each environment, and how it was given.
- Subnets: name, range, zone, public or private, what goes into each.
- Routing: to the internet, between subnets, to other networks.
- Connections to the outside: VPN, dedicated line, peering, the other end and its owner.
- Outbound access: what may call out, through what, to where.
- **For every security group or firewall rule set**: its name, what it is attached to, and
  every rule: direction, source or destination, port, protocol, why. One row each.
  "Everything open inside the network" is a rule too and needs its reason.
- Network access rules at subnet level, if used.
- Web firewall: rule sets, limits, what is logged, what happens on a block.
- Protection against overload from outside.
- Private access to platform services (endpoints), name resolution inside the network.

## Domains and certificates (`domain`)

- Domain names per environment, who owns the domain, where it is managed.
- Every DNS record: name, type, target, lifetime.
- Certificates: for which names, issued by whom, where kept, how renewed, who is told
  before one expires.
- Encryption of connections: lowest protocol version allowed, redirect from plain to
  encrypted.

## Servers and middleware (`compute`)

For every server, container service or function:

- Name, size (processor, memory, disk), number, zones, how it grows and shrinks and on
  what signal, lower and upper bound.
- Image or operating system, how it is patched and how often.
- Where it sits in the network, which security group, which identity it runs as.
- Settings of the runtime and middleware: version is in the architecture; here the
  parameters (memory limits, pool sizes, timeouts, time zone, locale, character set).
- Environment variables and configuration: each name, its value per environment, or where
  the secret is kept.
- Health check: path, interval, when an instance is taken out.
- Load balancer: listeners, ports, timeouts, stickiness, what it forwards to.
- Start and stop times for environments that do not run all day.
- Protection against deletion.

## Data stores (`data`)

For every database, cache, queue and file store:

- Name, engine parameters that differ from the default and why, size, storage and how it
  grows, zones, standby and failover.
- Where it sits in the network, which security group, port.
- Who and what may connect, as which user, with which rights (database users and their
  grants are rows of a list).
- Encryption at rest and in transit, and which key.
- Backup: how often, when, kept how long, where, whether a copy goes to another region.
- How restore is done and when it was last tried (the procedure belongs to the operation
  design; the settings belong here).
- Maintenance window, version upgrades (automatic or not).
- File stores: who may read and write, public access, versioning, lifecycle and deletion
  rules, allowed origins.
- What data may be copied from production to another environment, and how it is masked.

## External services (`external`)

For every service outside the system (payment, mail, messaging, maps, identity):

- Which account or contract per environment, test or production side of the provider.
- Endpoints per environment, allowed addresses in both directions.
- Credentials: where kept, how replaced.
- Limits of the provider (calls, volume), and what happens beyond them.
- Callback addresses the provider needs registered, per environment.

## Build and release tooling (`delivery`)

- Repository: where it is, who may merge and which branches are protected are settled in the
  working rules (`docs/rules/`, the `define-working-rules` skill); read them there and do not
  decide them again here. Ask here only what the pipeline needs: which branch or tag leads
  to which environment.
- Pipeline: what triggers it, its stages, where it runs, which identity it uses in each
  environment, what it may do there.
- Where build results are kept (image registry, package store), how long, who may read.
- Checks that must pass before a release (tests, scans), and who may skip them.
- How the infrastructure code is run: from where, by whom, where its state is kept, who
  may read the state, how two people are kept from running it at once.

Release steps themselves go into `deploy.json`.

## Monitoring and logs (`monitoring`)

- Which logs are collected from what, where they go, how long each is kept, who may read.
- Audit logs of the platform: on, where kept, protected from deletion.
- Metrics and dashboards: which, for whom.
- **Every alarm**: what is watched, the threshold, for how long, who is told and how. One
  row each.
- Who is on call (the roles; the names are not written here).

What people do when an alarm fires belongs to the operation design.

## Developers' working environment (`workstation`)

- What a developer needs installed, and in which versions (versions from the architecture).
- How the local environment is started, with which data.
- How a developer reaches the development environment (network, tools, credentials).

## Licences and contracts (`licence`)

- Paid products: licence type, count, who holds it, when it runs out.
- Support contracts with providers: level, who may open a case.

## How the code is set up (when the infrastructure is code)

Ask before the first resource; the answers go into `code` and `tokens` of `project.json`.

- Which tool, and which version is fixed? Which providers or plugins, in which version, with
  which settings (region, default tags, allowed accounts)? Read the versions from the
  release pages on the day.
- Where is the state kept, who can read it (it holds every value of the environment), how
  is it locked, and how are the environments kept apart? What creates that place, since the
  code that needs it cannot?
- How is an environment chosen when the code is run: variable files, workspaces, folders?
  What is the exact command?
- Who or what runs the code (a person, a pipeline), signed in how, with which role in which
  account?
- In which units is the code run (roots, stacks, modules applied on their own), and in
  which order? How does a value made in one unit reach another?
- Which values are only known when the code is run (a release tag, an account id)? Each is a
  token with a name, what it stands for and where it comes from.
- When something else also changes a resource the code creates (a release pipeline, auto
  scaling, a rotation), which one owns which argument?
