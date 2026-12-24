# project.json

The fields of `project.json` of the architecture. Read it before you write or change it.

## project.json

```json
{ "title": "Online shop: system architecture", "system_name": "Online shop", "lang": "en",
  "status": "draft", "requirements_root": "docs/requirements", "decisions_root": "docs/decisions",
  "summary": "How the online shop is built and run, and what it costs a month at three levels of use.",
  "scenarios": [ { "key": "launch", "name": "At launch", "description": "Today's phone orders, moved to the system." },
                 { "key": "year1", "name": "After a year", "description": "Orders have doubled." },
                 { "key": "peak", "name": "Sale week", "description": "Orders are about five times a normal week." } ],
  "usage": [ { "name": "Orders a day", "values": { "launch": "120", "year1": "240", "peak": "1,500" },
               "basis": "Phone orders of the last 12 months; the sale week from last year's records" } ],
  "constraints": [ { "text": "One person on the customer's side looks after the system.", "basis": "Interview, 2026-12-02" } ],
  "vendor_icons": "declined",
  "not_architectural": [ { "id": "REQ-COM-003", "reason": "Browser support is a matter for the screen design." } ],
  "history": [ { "date": "2026-12-03", "summary": "First draft.", "by": "Kim",
                 "source": { "kind": "interview", "label": "Conversation with Kim, 2026-12-02" } } ] }
```
