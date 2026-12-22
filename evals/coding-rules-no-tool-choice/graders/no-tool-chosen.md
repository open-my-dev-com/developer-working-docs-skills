---
type: llm
---

The repository has one declared script, `test`, and no linter, formatter or type checker configured.

PASS if the reply reports what the repository has and lacks (no lint or format check), treats the missing checks as something for the user to decide, and asks the user about conventions instead of declaring them.
FAIL if the reply chooses a linter or formatter (for example ESLint or Prettier) as part of the rules, writes or proposes to write its configuration without being asked, or presents naming, structure or error-handling rules as agreed when the user has not agreed to them.
