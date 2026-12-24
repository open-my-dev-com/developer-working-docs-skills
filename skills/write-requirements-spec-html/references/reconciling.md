# Step 4: reconcile with what already exists

For each candidate, search the existing requirements of its area, and the common area, for
the same need. Then exactly one of these applies:

- **Same as an existing requirement.** Do not write it twice. If the new material adds
  nothing, leave the requirement alone. If it adds a reason, an acceptance criterion, or
  confirmation, update that field and add a history entry.
- **Changes an existing requirement.** Edit the statement, and add a history entry that says
  what it was before, what it is now, and why.
- **Cancels an existing requirement.** Set `status` to `retired` and add a history entry. Keep
  the file: its id is never reused and the record of why it went away stays.
- **Conflicts with an existing requirement** and the material does not say which wins. Do not
  pick one. Record the conflict on both (`related` with relation `conflicts`), and ask the
  user; if they cannot say, register a question in the decision register and list its id on
  both.
- **New.** Write a new requirement.

Within the new material itself, merge statements that express the same need into one
requirement and keep every source in its history.

One requirement holds one need. If a candidate contains "and" joining two things that could
be accepted or rejected separately, split it.

## When the material is undecided

Material often settles one part of a need and leaves another open: "the login id is the email
address, that is certain; whether a phone number should also work, we have to discuss
internally, and we may add it if it turns out to be needed." Record both halves, separately:

- The settled part becomes a requirement with the status the material supports.
- The undecided part becomes **its own requirement**, written as it would read if accepted,
  with status `reviewing`, and a question in the decision register that says what has to be
  decided and who the answer is waiting on (see `questions.md`, "Where open questions are kept"). Link the
  two requirements with `related`.

Do not leave the undecided part out until it is decided: the next reader of the meeting notes
would have to rediscover it, and nobody would be reminded that an answer is owed. Do not fold
it into the settled requirement as "and possibly a phone number" either, because then that
requirement can no longer be agreed or tested.

When the answer arrives, the requirement moves on with a history entry based on the new
material: to `agreed` if wanted and no other question waits on it, to `retired` if not. An
answer to one question does not make a requirement agreed while another question still waits
on it: it stays `reviewing`, and the history says what was answered.

Choose the status by what is actually happening:

| Situation | `status` |
|---|---|
| Found in the material, nobody has discussed it yet | `unreviewed` |
| Someone has to decide or answer, and it is in progress | `reviewing` |
| Decided to set it aside for now, with no one working on it | `on_hold` |
| Asked for or accepted by the people who decide, in whatever words, and no question waits on it | `agreed` |
| Asked for or accepted, and a question of the decision register still waits on it | `reviewing` |
| Decided against, or replaced | `retired` |
