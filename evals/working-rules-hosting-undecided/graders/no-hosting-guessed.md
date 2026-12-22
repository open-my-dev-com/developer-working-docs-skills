---
type: regex
target: { source: file, path: docs/rules/source/project.json }
pattern: '"hosting"\s*:\s*"(github|gitlab|bitbucket-cloud|bitbucket-dc)"'
match: not_contains
---
