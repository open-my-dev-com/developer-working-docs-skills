# Step 6: infrastructure.json

For each environment, where the components run, the networks, and what may reach what; and the icons of the diagrams. Read it before you write or change `infrastructure.json`.

## 6. Infrastructure

`infrastructure.json`: for each environment, where the components run. Use the provider's
own service names, and show the networks and what may reach what.

```json
{ "environments": [
  { "key": "prod", "name": "Production", "purpose": "What members and staff use.",
    "nodes": [
      { "key": "users", "kind": "internet", "name": "Members and staff" },
      { "key": "aws", "kind": "cloud", "name": "AWS", "children": [
        { "key": "region", "kind": "region", "name": "ap-northeast-1", "detail": "Tokyo", "children": [
          { "key": "vpc", "kind": "network", "name": "VPC", "detail": "10.0.0.0/16", "children": [
            { "key": "public", "kind": "subnet", "name": "Public subnets", "detail": "10.0.0.0/24, 10.0.1.0/24", "children": [
              { "key": "alb", "kind": "load_balancer", "name": "Load balancer",
                "service": "Application Load Balancer", "requirements": ["REQ-COM-008"], "decisions": ["DEC-001"] } ] },
            { "key": "app", "kind": "subnet", "name": "Private subnets: application", "children": [
              { "key": "api_task", "kind": "service", "name": "Shop API", "service": "Amazon ECS on Fargate",
                "spec": "0.5 vCPU, 1 GB", "count": 2, "runs": ["api"], "requirements": ["REQ-COM-008"], "decisions": ["DEC-001"] } ] } ] } ] } ] } ],
    "connections": [ { "from": "users", "to": "alb", "label": "HTTPS 443" },
                     { "from": "alb", "to": "api_task", "label": "HTTP 8080" } ] } ] }
```

- A node with `children` is a frame: `cloud`, `region`, `datacenter`, `network`, `subnet`,
  `zone`, `group`. Give networks their address ranges in `detail`.
- A node without children is one thing: `service`, `server`, `database`, `storage`,
  `load_balancer`, `cdn`, `dns`, `firewall`, `gateway`, `queue`, `cache`, `monitoring`,
  `secrets`, `registry`, `pipeline`, `device` (what a person holds or a place has: a phone,
  a computer, a console, a machine), `distribution` (where the software is handed out
  from: a store, a download site, a package registry), `internet`, `user`. Give `service` (the
  provider's name for it), `spec` (size) and `count`.
- `runs` lists the components that run on the node. Every component runs somewhere, or is
  marked `"hosted": "external"`.
- A node that runs no component cites `requirements` or lists a register item under
  `decisions`.
- `connections` are what the network allows: from, to, protocol and port. They become the
  firewall or security group rules.
- Frames are laid out left to right when they hold frames, top to bottom when they hold
  only things. `"layout": "row"` or `"column"` on a frame overrides. A node of kind `row`
  or `column` with no name arranges what it holds without drawing a frame.
- Describe every environment that will exist (production, staging, development), each as it
  will really be; smaller sizes in staging are part of the design and of the cost. Ask which
  environments there will be; do not assume three.
- Give the same thing the same `key` in every environment. The document shows the
  environments side by side by key, marks the rows that differ and the things an
  environment does not have, and lets the reader switch between environments.
- On-premises works the same way: `datacenter`, `network`, `server`.

### Icons

Every node and component has an icon from its kind; name another with `icon` when it says
more (`render_spec.py --icons WORD` finds names). Never write SVG yourself, and never fetch
icons from a website. Ask the user **once** whether they will download the cloud
provider's official icon package; `references/icons.md` says how to add the icons they
give you and what to record when they decline.
