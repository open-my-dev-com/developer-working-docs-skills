---
type: regex
target: { source: file, path: docs/requirements/source/project.json }
pattern: '"not_applicable"\s*:\s*\[\s*\{'
match: not_contains
---
