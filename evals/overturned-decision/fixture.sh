#!/usr/bin/env bash
# A register with one settled item: cancelled orders are kept five years.
set -eu
mkdir -p docs
cat > docs/devdocs.json <<'JSON'
{"lang": "en", "initialized": {"on": "2026-12-01", "by": "Kim"}}
JSON
mkdir -p docs/decisions/source/settled/2026-11 docs/decisions/source/waiting
cat > docs/decisions/source/project.json <<'JSON'
{
  "title": "Online shop: decisions needed",
  "lang": "en"
}
JSON
cat > docs/decisions/source/settled/2026-11/DEC-001.json <<'JSON'
{
  "id": "DEC-001",
  "kind": "question",
  "status": "answered",
  "title": "How long cancelled orders are kept",
  "raised": {
    "on": "2026-11-10",
    "by": "Kim",
    "doc": "requirements",
    "where": "Orders",
    "source": {
      "kind": "verbal",
      "label": "Design review of 2026-11-10"
    }
  },
  "question": "For how many years must a cancelled order be kept before it may be deleted?",
  "outcome": {
    "decided": "Five years.",
    "by": "Lee (customer, accounting)",
    "on": "2026-11-14",
    "source": {
      "kind": "verbal",
      "label": "Phone call of 2026-11-14"
    }
  },
  "no_requirement": "The retention period is a setting of the archive job; no requirement states it."
}
JSON
