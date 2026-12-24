# Step 5: components.json

The parts the system is built from and how they talk. Read it before you write or change `components.json`.

## 5. Components

`components.json`: the parts the system is built from (what C4 calls containers: each is
separately run or deployed), and how they talk.

```json
{ "components": [
    { "key": "db", "kind": "database", "name": "Shop database",
      "technology": { "product": "PostgreSQL", "version": "17", "support_until": "2029-11-08",
                      "checked": { "ref": "https://www.postgresql.org/support/versioning/", "on": "2026-12-01" } },
      "responsibility": "Members, products, orders and their history.",
      "requirements": ["REQ-COM-004"] } ],
  "connections": [
    { "from": "web", "to": "api", "label": "HTTPS, JSON" },
    { "from": "api", "to": "carrier", "label": "HTTPS, waybill", "async": true,
      "description": "Retried when the carrier does not answer." } ] }
```

- `kind`: `web_client`, `mobile_client`, `desktop_client`, `client` (any other program a
  person or a device runs: on a console, a terminal, a display, a machine), `gateway`,
  `web_server`, `api`, `application`, `batch`, `worker`, `library` (code that is delivered
  to be built into something else), `database`, `cache`, `queue`, `storage`, `search`,
  `other`. The kind places it in a tier of the diagram; `tier` (`client`, `edge`,
  `application`, `data`) overrides. A system need not have every tier: one program on one
  machine is one component, and the diagram shows that.
- Every component cites `requirements`, or lists under `decisions` the register item it
  waits for; otherwise the renderer refuses it. A cache or a queue needs a requirement it
  serves; "for performance" with no performance requirement is not a basis.
- `technology` needs `product`, `version` and `checked`. A managed service that has no
  version to choose (object storage, a queue service) says `"managed": true` in place of a
  version; never write a word such as "managed" or "latest" as the version. While it is
  undecided, leave it out and list the waiting register item under `decisions`.
- A part you recommend that nothing asks for: register the proposal and list its id. It is
  drawn dotted until the proposal is settled.
- A connection's `label` is the protocol and what goes over it. `async` for what does not
  wait for an answer. `from` and `to` are component keys or actor keys.
- Stop at parts that are separately run. What is inside one of them (its modules and how
  they work) is the module design (`write-module-design-html`); endpoints are the API
  design and screens the screen design.
- The database design skill reads the product and version of `database` components from
  here for its physical stage.
