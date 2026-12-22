# Situations that come up after the first writing

Read the part that applies.

## When the customer has its own format

Some customers want this document in their own template. Before delivering, look at
`docs/formats/` (the map `docs/INDEX.md` lists the formats and the kinds of document each
applies to; this document is the kind `database`).

- **A writing process applies**: write and confirm the source here as always, then make the
  customer's document by following that `process.md` step by step. Where it does not cover a
  case, do not improvise the format: settle it with the `adopt-company-format` skill, which
  adds it to the process, and then continue.
- **The customer has a format and no process exists yet**: run `adopt-company-format`
  first. It establishes the process once; this skill does not work a template out itself.
- **No company format**: the document rendered here is the deliverable.

## When a requirement changed

1. Read the requirement's last `history` entry: what changed, and on what basis.
2. For each place that names it, decide with the user whether it has to change. Propose
   the change; do not make it silently, and do not change places the requirement does not
   touch.
3. Make the agreed changes, in every stage the change reaches (an entity, its attributes, the physical definition), and render.
4. **A place that is still right needs no edit, but it does need the user's word.** Once the user has looked at the affected entities again and agrees, confirm the stage again with a new `confirmed_on`; that is what takes them off the list.
   Never move a confirmation date on your own to clear the list.
5. When the change raises something nobody can answer yet, register it (`track-decisions`)
   instead of guessing.
