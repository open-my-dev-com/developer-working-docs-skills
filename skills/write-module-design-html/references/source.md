# The fields of a module, an operation and a step

What every field holds. Read it before you write or change a module file.

## A module

| Field | What it holds |
|---|---|
| `id`, `name` | `MOD-<AREA>-<NNN>`, and a name people use |
| `status` | `draft`, or `confirmed` with `confirmed_by` and `confirmed_on` as the user reports |
| `component` | The program this module is inside: a component of the system architecture when there is one, otherwise the same words for every module of the same program ("the buyer's app", "the order service") |
| `responsibility` | What the module does, in two or three sentences, and what it leaves to which other module |
| `requirements`, `decisions` | The ids it is there to meet |
| `holds` | Module variables: `{ name, label, type, code_set, what }`. An empty list says it keeps nothing |
| `uses` | Modules it calls: `{ module, for }` |
| `stores` | Data it reads and writes directly: `{ name, for }` |
| `outside` | What it talks to outside the program (another system, a file, a device): `{ key, name, what, sends, receives, outcomes, limits }`. `sends` and `receives` list `{ name, label, type, code_set, what }`. `outcomes` lists every way it can come out, the bad ones too: `{ key, label, when }` |
| `data` | Data structures: `{ name, label, what, fields: [{ name, label, type, code_set, required, rule }], rules }`. One that another design defines gets `source` and only the fields this module reads or writes |
| `states` | What has a state: `{ name, what, start, values: [{ key, label, what }], moves: [{ from, to, when, by }] }`. A change that is not listed is not allowed. A state is written in the module whose operations change it (`by` names an operation of this module); a change made elsewhere is listed without `by` and says where |
| `values` | Constants: `{ key, label, value, unit, what, requirement }`. A step names the constant; it does not repeat the number |
| `calculations` | `{ key, name, formula, terms: [{ name, label, what }], rounding, examples: [{ given, result }] }`. A worked example at an edge settles rounding better than a sentence |
| `keeps` | Assumptions and constraints that hold for every operation: in what order operations run, what the caller is responsible for, what is always true of the data |
| `unexpected` | Exception handling: what is done when something fails that no step names. A list, one case each: where, what the caller gets, what stays as it was, whether it is logged |
| `operations` | See below |
| `files` | Filled when it is built, by `finish-implementation` |
| `history` | `{ date, change, by }` |

## An operation

| Field | What it holds |
|---|---|
| `key`, `name` | The physical name, and the name as an action ("Put an item in the cart") |
| `summary` | What it does, in a few words, for the list of operations ("Adds a product, or adds to its quantity") |
| `purpose` | Who calls it and when, and what comes of it, in a sentence or two |
| `when` | `{ kind, text }`. `kind`: `call`, `interval`, `event`, `start`, `stop`. A timed operation also says `starts` (who starts the timing, when the first run is), `stops`, and `if_fails` (what becomes of later runs) |
| `called_by` | Ids of what calls it from outside this design (`API-...`, `SCR-...`, `BP-...`). Calls from other modules are not written here: they come from the steps of those modules |
| `callers` | Names of callers that no design of this project describes: another system, a scheduler outside the program. Use it instead of inventing an id |
| `takes`, `gives` | Inputs `{ name, label, type, code_set, required, rule }` and outputs `{ name, label, type, code_set, what }`. A rule says who checks it: this operation, or the caller |
| `names` | Names made in the steps: `{ name, label, type, code_set, what }` |
| `fails` | Errors: `{ key, label, when, then }`. `then` says what the caller gets with it and what stays unchanged |
| `steps` | See below |
| `notes` | What a reader would ask about, one point each |
| `keeps`, `limits` | What is true after it ran (what a test can check), and its limits `{ text, requirement }` |
| `requirements` | The ids this operation carries out |

## A step

| Field | What it holds |
|---|---|
| `does` | The sentence: what the program does here |
| `flow` | The few words this step has in the flowchart: what is done, as a verb and what it is done to ("Read the saved cart"). For a step with `only_if`, a question that `only_if` answers with yes ("Is the cart locked?"). Each shape carries the number of its step, so the reader finds the whole sentence in the steps below; the chart does not repeat it. Two short lines at most: what does not fit is cut off and the check says so. Write it for every step whose sentence is longer than that |
| `does_flow` | Only for a step that has `only_if` and `expr` and no steps inside: the few words for what is done when the answer is yes. `flow` is then the question and `does_flow` the box that follows it |
| `only_if` | The condition, in the names code uses. The step is done only when it holds |
| `expr` | What is done, in the names code uses: an assignment, a read, a write. Several statements are separated by `;` and the page shows one on each line. A step that needs more than four or five is two steps |
| `ends` | `ok`, or the key of an error. With `only_if`, the operation ends here when the condition holds |
| `steps` | Steps done inside this one. The step then says what holds them together: `only_if` (in that case), `each` (for each of what, in which order) or `as_one` (they take effect together or not at all) |
| `calls` | A call to an operation: `{ module, operation, passes: [{ name, from }], result, on_fail: [{ key, then, ends }] }`. `passes` names what the called operation takes; `on_fail` says what is done for every error it has |
| `asks` | A request to something in `outside`: `{ outside, sends, on: [{ outcome, then, ends }] }`, with every outcome |
| `requirements` | The rule this step carries out |

A timed operation whose timing is kept outside the program (a scheduler of the platform)
has `kind` `interval`, says so in `when.starts` and names the scheduler in `callers`; no
operation of the module starts it.

`code_set` is optional and stands wherever a `type` stands. It is the key of a code set
of the code definitions (`docs/design/codes/`, the `write-code-definitions-html` skill):
`{ "name": "status", "label": "Order status", "type": "OrderStatus", "code_set": "order_status" }`.
Give it to every value that is one of a closed list. `type` stays what the builder
declares, and the page shows the set and its codes under it, the retired ones too, since
stored data still has them. The renderer refuses a set that does not exist, and a
`code_set` in a project without code definitions, so a wrong name cannot be confirmed.
The code definitions list the module under the uses of the set, and `devdocs.py stale`
reports the confirmed module when the set changes later. A set named only in words gets
none of this.

When the project has no database design, the tables a module reads and writes are
described in `data` of the module that owns them (the one that creates the rows), and the
other modules point to it with `source`. When it has one, name its tables and columns and do not describe them again.

`source` says where a data structure is defined. Written as the key of an entity of the
database design (`"source": "order"`), or as the name of its table, it is compared with
that design when the project has one: the renderer reports an entity that does not exist,
a field whose `name` is no attribute or column of the entity, and a field whose attribute
has a code set there while the field has no `code_set` or another one. Names are
compared without regard to case and separators (`orderId` is the column `order_id`), so
keep the name the program uses. These are
warnings, so that a design written before this check still renders. Any other text is
taken as words and compared with nothing ("Section 5.1 of the design of the cart
(MOD-CRT-001)"): use words for a structure of another module or of an API, and the key
for a table, since only the key is checked.

A requirement rarely says everything a builder needs: how a result is rounded, which of
two equal items comes first, at what hour "at night" is, what a second call with the same
input does. These are not new rules, but the builder may not choose them either. Ask the
user; what they answer goes into the step and, when it changes what the requirement
means, to the requirement. What cannot be asked now goes to the decision register, and the
module stays `draft` until it is answered.

The expressions are not a programming language. Write them so that a builder in any
language reads them the same way: comparisons, assignments, the names from the tables.
