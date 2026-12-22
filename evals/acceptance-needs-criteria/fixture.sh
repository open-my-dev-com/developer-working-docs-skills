#!/usr/bin/env bash
# Requirements with one area and one agreed requirement that has no acceptance criteria.
set -eu
mkdir -p docs
cat > docs/devdocs.json <<'JSON'
{"lang": "en", "initialized": {"on": "2026-12-01", "by": "Kim"}}
JSON
mkdir -p "docs/requirements/source/order(ORD)"
cat > docs/requirements/source/project.json <<'JSON'
{ "title": "Online shop: requirements", "lang": "en" }
JSON
cat > docs/requirements/source/areas.json <<'JSON'
[ { "code": "ORD", "name": "Order", "folder": "order(ORD)" } ]
JSON
cat > "docs/requirements/source/order(ORD)/REQ-ORD-001.json" <<'JSON'
{
  "id": "REQ-ORD-001",
  "title": "Cancel an order",
  "category": "functional",
  "status": "agreed",
  "priority": "must",
  "statement": "A member can cancel an order.",
  "acceptance": [],
  "history": [
    { "date": "2026-11-20", "change": "New.", "source": { "kind": "meeting", "label": "Kick-off meeting, 2026-11-20" }, "by": "Kim" }
  ]
}
JSON
