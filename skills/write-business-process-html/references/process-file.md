# Step 4: a process file, and project.json

Every field of a process and of its steps with an example, the lanes, the icons, how a recommended step is shown as a proposal, and `project.json`. Read it before you write or change a process.

## Contents

- 4. Write a process
- project.json

## 4. Write a process

```json
{
  "id": "BP-ORD-002",
  "title": "Cancel an order",
  "purpose": "A member takes back an order before it is prepared.",
  "trigger": "A member asks to cancel an order.",
  "outcome": "The order is cancelled and refunded, or the member knows why it cannot be.",
  "status": "draft",
  "steps": [
    { "key": "ask", "lane": "member", "kind": "start",
      "name": "Ask to cancel the order",
      "means": "new_system", "change": "changed",
      "now": "Phones the shop.",
      "requirements": ["REQ-ORD-001"] },
    { "key": "time", "lane": "shop", "kind": "decision",
      "name": "Within 1 hour of payment?",
      "means": "new_system", "change": "new", "icon": "clock",
      "requirements": ["REQ-ORD-001"],
      "next": [ { "to": "cancel", "when": "yes" }, { "to": "refuse", "when": "no" } ] }
  ]
}
```

A step has:

- `key`: lowercase, unique in the process, stable.
- `lane`: who does it; a lane key from `project.json`. A system is a lane like any other.
- `name`: what is done, as a short sentence with a verb. A decision is written as a question.
- `kind`: `start`, `task` (the default), `decision` or `end`. A process has at least one
  start and one end. More than one end is normal: a flow can end well or end refused.
- `means`: how it is done: `manual`, `phone`, `email`, `paper`, `spreadsheet`,
  `existing_system`, `new_system`, `external_system`.
- `change`: `same`, `changed`, `new`, `removed`.
- `now`: for `changed` and `removed`, how the step is done today, in one sentence: who,
  with what (which file, which screen, who phones whom). A `new` step has none.
- `requirements`: for `changed`, `new` and `removed`, the requirement ids that ask for it.
- `detail`, `input`, `output`: optional; what exactly is done, what is needed, what results.
  Write `detail` only when it adds a fact the `name` lacks; never restate the name.
- `icon`: optional; see Icons.

**Flow.** A step leads to the one written after it unless it says otherwise. A step with
`next` leads only where `next` says: to hand over to another process and also go on here,
list the following step in `next` too, each entry with its `when`. Give `next`, a
list of `{ "to": "<key>", "when": "<condition>" }`, where the flow branches or jumps. A
decision needs two or more entries, each with `when`. Going back to an earlier step is
written the same way and is drawn as a dashed return line.

**Removed steps** are not part of the new flow, so nothing leads to them by default. Say
where a removed step used to sit with `"after": "<key>"`, and where it led with `next`. It
is drawn in its place, struck through, with faint lines.

**Detail.** Write steps at the level where one person or one system does one thing. "Process
the order" is too coarse to design from; "check stock", "authorize payment" and "confirm the
order" can each be built and tested.

### Lanes

`project.json` lists the lanes once, in the order they should appear from top to bottom:

```json
"lanes": [ { "key": "member", "name": "Member", "kind": "customer" },
           { "key": "shop", "name": "Shop system", "kind": "system" },
           { "key": "warehouse", "name": "Warehouse team", "kind": "team", "icon": "warehouse" } ]
```

`kind` is `person`, `team`, `organization`, `customer`, `system` or `external`. Use the
actors and stakeholders of the requirements specification, with the same names. Only lanes a
process uses are drawn in its diagram.

### Icons

Icons make a flow readable at a glance, so use them deliberately and consistently.

- Every lane has an icon, from its `kind` unless `icon` names another.
- Every step shows an icon in the diagram: the one named in `icon`, or else the icon of its
  `means`. Name an `icon` when it says what happens better than the means does: `mail` for
  "send a confirmation email", `search` for a check, `truck` for a hand-over to the carrier.
- Use the same icon for the same kind of action in every process. An icon that means
  "notify" in one flow and "wait" in another is worse than none.

The icons are the whole Lucide set (about 2,500), kept inside the skill at a fixed version.
Do not list or read `icons.json`; search it for the few names you need:

```bash
python3 <skill-dir>/scripts/render_spec.py --icons approve
python3 <skill-dir>/scripts/render_spec.py --icons invoice
```

It prints the icons whose name or tags hold every word, best match first. Search in
English, one word at a time; try a more general word when nothing fits. The renderer
refuses a name that is not in the set, and a rendered document holds only the icons it
uses.

Common ones, to keep processes alike: `user`, `users`, `building-2`, `headset`, `store`,
`warehouse`, `truck`, `monitor`, `server`, `database`, `globe`, `smartphone`, `bot`, `cog`,
`hand`, `phone`, `mail`, `message-square`, `bell`, `send`, `file-text`, `sheet`, `printer`,
`clipboard-list`, `receipt-text`, `pencil`, `search`, `circle-check`, `calculator`, `clock`,
`shopping-cart`, `package`, `scan-barcode`, `credit-card`, `banknote`, `play`, `flag`.
Prefer one of these when it fits, and look for another only when none says what the step
does.

Never write SVG yourself and never take an icon from a website or a file the user did not
give for that purpose. When nothing in the set fits, leave `icon` out; the step then shows
the icon of its means.

### Proposals

When it helps the user to see a recommended step in the flow before deciding, register a
proposal with the `track-decisions` skill (what you recommend, in plain words, and why; who
approves) and put the step into the flow with the item's id:

```json
{ "key": "list", "lane": "warehouse", "name": "Open the picking list on screen",
  "means": "new_system", "change": "new", "decisions": ["DEC-009"] }
```

A step that lists a waiting proposal is drawn with a dotted outline and listed on the
Traceability tab, and **a process cannot be confirmed while it has one**. It ends in one of
two ways: the proposal is approved, becomes a requirement, and the step cites that
requirement; or it is rejected and the step is removed.

## project.json

- `title`, `summary`, `lang`.
- `decisions_root`: normally `docs/decisions`, the decision register. Proposals and
  questions are read from there.
- `requirements_root`: normally `docs/requirements`. With it the document shows requirement
  titles and finds the requirements that appear in no process.
- `areas`: `code`, `folder`, `name`.
- `lanes`: see Lanes.
- `no_process`: requirements that belong to no flow, each with `id` and `reason`.
- `history`: one entry per change: `date`, `summary`, `source` (`kind`, `label`, `ref`),
  `by`. The source is what the change was based on: a requirement, meeting notes, the
  conversation with the user.
