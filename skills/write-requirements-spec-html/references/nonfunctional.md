# Step 5: the non-functional checklist

Non-functional requirements are the ones people forget to state. Go through this list on the
first version, and again whenever the scope changes. For each quality the project has either
at least one requirement, or a recorded reason why it does not apply, or it stays visibly
unconfirmed.

| `quality` | Ask about |
|---|---|
| `performance` | How fast it must respond or run (response time, frame rate, start-up, the length of a job), how much it must handle (throughput, data volumes, peak load), and what it may use (memory, storage, battery, network) |
| `compatibility` | What it must work with and on: other systems, devices, operating systems, browsers, and their versions |
| `interaction` | Who the users are, accessibility, languages, learnability |
| `reliability` | Operating hours, acceptable downtime, recovery after failure, backups |
| `security` | Authentication, authorization, personal data, audit, legal obligations |
| `maintainability` | Who maintains it, how changes are released, logging for diagnosis |
| `flexibility` | Expected growth, installation targets, replaceability of parts |
| `safety` | Whether any function can cause harm to people, property, or the environment |
| `operations` | Monitoring, support hours, operating procedures, reporting |
| `migration` | Data and users to move from an existing system, cutover, parallel running |
| `environment` | Where it runs (servers, the users' own devices, a store or channel it is handed out through), and what the customer already mandates |

The first eight are the product quality characteristics of ISO/IEC 25010:2023 other than
functional suitability; the last three come from the IPA non-functional requirements grades.
Ask only what fits the project, in the user's terms, and also ask whether there is anything
of this kind that the list did not cover.
