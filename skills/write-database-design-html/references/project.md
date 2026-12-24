# The entity file and project.json

What an entity file holds across the three stages, and the fields of `project.json`. Read it before you write or change either; `source.md` has the fields of an entity in detail.

## Entity file

One file per entity under `source/<area>/`, holding all three stages: the definition and
requirements (conceptual), `attributes` and `normalization` (logical), `physical` (table,
columns, indexes, checks, options, statements, volume). **Read `references/source.md`,
"Entity file", before writing one**: it has a whole file as an example.

## project.json

- `title`, `summary`, `lang`.
- `requirements_root`: where the requirements specification is, normally
  `docs/requirements`. With it, the Traceability tab shows requirement titles and finds the
  agreed requirements the design does not reflect.
- `stages`: for each of `conceptual`, `logical`, `physical` a `status`, and when confirmed
  `confirmed_by` and `confirmed_on`.
- `dbms`, `ddl_run` and `naming`: see the physical stage. `architecture_root`: normally
  `docs/design/architecture`.
- `codes_root`: normally `docs/design/codes`, the code definitions that `code_set` points into.
- `decisions_root`: normally `docs/decisions`, the decision register. Proposals and
  questions are read from there.
- `areas`: `code`, `folder`, `name` for each area that has entities.
- `conventions`: rules that apply across tables, each with `key`, `rule` and `requirements`.
- `no_data`: requirements that need no data, each with `id` and `reason`.
- `layout.pins`: optional, `{ "<entity key>": <column number> }`, to fix an entity's column
  in the diagrams when the automatic layout puts it badly. Columns count from 0 at the left.
- `history`: one entry per change: `date`, `stage`, `summary`, `source` (`kind`, `label`,
  `ref`), `by`. The source is what the change was based on: a requirement, a discussion
  record, the architecture design.
