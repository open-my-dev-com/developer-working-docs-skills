---
name: write-module-design-html
description: Designs the inside of a program under docs/design/modules/, from the requirements and a conversation with the user. Each module is one design document a builder reads from the top, with an overview, its operations, its variables, and for each operation the inputs, outputs and names (logical and physical), a flowchart, the steps as a sentence with its expression, and the errors, in enough detail to write the code from without deciding anything. One JSON source renders to HTML and Markdown. Use for module design, internal or detailed design, the design of processing logic, or when the user asks how something should work inside before it is built.
---

# Write the module design

The other designs say what a program looks like from outside: a screen to the person who
uses it, an API to the program that calls it, a table to the data that is kept. This one
says what happens **inside**: into which modules one part of the system is divided, what
each is responsible for and holds, and in which steps it does its work.

It is for any program that has work of its own to do: a service behind an API, a batch
job, an application on a device, a library. A project whose whole logic is the flow of
its APIs may not need it; say so instead of writing one to fill a list.

**The measure is one sentence: a person who has this document and the documents it cites
can write the code without deciding anything about what the program does.** They still
choose names, the language's constructs and the layout of files. They do not choose an
order, a limit, a default, what happens when something fails, or which module is asked.
When you notice the builder would have to guess, the design is not finished.

This is a design, not code. Do not write functions, classes or signatures here: the
language decides those, and the code is their record. A step gives the condition and the
assignment in the names the code will use, and no more.

## What goes where

| It is about | It is written in | Here |
|---|---|---|
| What must happen, the rule itself, the numbers | The requirements | Cited by id in the step that carries it out. A number that is in a requirement may be repeated in a step so the step can be read alone; a rule that is in no requirement is a question for the user, not something to add here |
| The parts that run separately, and their connections | The system architecture | `component` names the part this module is inside |
| What another program calls | The API design | `called_by` names the API; the flow of the API names the module it hands over to |
| A closed list of values, the states of a thing and the changes allowed | The code definitions | Named by their codes in backticks |
| The shape of what is stored | The database design | A step says what it reads and writes, by the names used there |
| Responsibility, what is held, the order of work, who asks whom | **Here** | |

Get the requirements from the lookup of `find-dev-docs` (`devdocs.py requirements`, then
`devdocs.py requirements <AREA>`), not by opening every file. When a design exists
already, `render_spec.py docs/design/modules --brief` prints every module with its
operations; `--brief MOD-... ...` prints those modules in full. Read the list whole, so
that you do not add what exists under another name, and take in full what you will change
and what it calls or is called by.

## Order of work

1. **Find the modules.** From the requirements of the area and what the user says: what
   are the separate jobs inside this part of the system? One module has one
   responsibility that fits in one sentence without "and". Propose the list with one
   sentence each, and settle it with the user before writing any operation.
2. **For each module, what it holds.** What must it remember from one call to the next?
   If nothing, say nothing: that is a fact about the module, and it decides how it can be
   tested and run more than once.
3. **Its operations.** What can it be asked to do, and what does it do by itself (at an
   interval, when something happens, when the program starts or stops)?
4. **For each operation, the steps**, with every case: what if the thing is not there,
   was already done, changed meanwhile, the other side does not answer.
5. **Who asks whom.** Every call between modules, and every call from outside.
6. Render, read the warnings, and read the page as the builder would.

Work one module at a time with the user. Ask what you cannot find in the requirements, one
question at a time, with what depends on the answer; what the user tells you they want is
decided. What stays open goes to the decision register (`track-decisions`) and the module
stays `draft`.

## How the document reads

A builder reads one module from the top and writes the code. The page puts every module
in the same order, and the source follows it:

1. **Overview**: what the module does, and who it deals with (callers, the modules it
   calls, what it talks to outside, the data it reads and writes).
2. **Operations**: every operation in one table.
3. **Module variables**: what it keeps between two calls.
4. **Each operation in detail**: what it is for, its inputs, outputs and names, its flow
   as a chart, its steps, its errors.
5. **Reference**: data structures, states, constants, calculations, external interfaces.
   What the steps refer to, looked up while reading them.
6. **Common to all operations**: assumptions and constraints, exception handling.

The change history of the module stands at the top.

## How to write it

Four rules decide whether a builder can read the design. They matter more than any field.

**Every name has two names.** The physical name is the one code uses (`dirty`,
`MAX_QUANTITY`, `LOCKED`). The logical name (`label`) is what a person calls it, in the
language of the document ("save-needed flag", "most per line", "locked"). Every variable,
field, input, output, constant, state value, error and name made in a step has both. The
page puts them side by side in the table of each operation, so nobody looks a name up.
The logical name says what the name **means**. It does not say one occasion on which it
is used: a state named `LOCKED` is "locked", not "being paid for", even when payment is
today the only reason to lock.

**A step is a sentence and an expression that say the same thing.** `does` is the
sentence: what the program does in this step, as an action (it checks, reads, sets,
adds, asks, gives back). `only_if` and `expr` are the same thing in the names code uses.
Write the sentence from the expression, not from the story behind the design. "Checks
whether the cart is locked; stops when it is" goes with `cart.state == LOCKED`. "A cart
being paid for cannot be changed" is a requirement, not a step, and "checks whether it is
being paid for" is narrower than the expression: it turns false the day there is a second
reason to lock, while the expression stays right.

**A description starts with what the thing is used for.** For a variable: which
operations set it and which read it, then when its value changes. "Whether there is a
change to save: set by the operations that change the cart, read by the timed save, which
writes the file only when it is set and then clears it" can be built from. "True when the
cart changed since the last save" leaves the reader asking what it is for.

**Nothing is said in passing.** A step does not carry a reason, a reminder or a second
case in the same sentence. What a reader would ask about goes in `notes` of the operation,
one point each.

**A type is something a builder can write down.** `type` holds a type and nothing else:
a basic type (`integer`, `number`, `text`, `boolean`, `time`, `bytes`), a name that
`data`, `states` or the code definitions define (`CartLine`, `CartState`), or a
collection of those in a fixed form: `list<CartLine>`, `set<text>`, `map<text, Coupon>`,
`integer[][]`. When the conventions of the project name the language, write the types of
that language. A phrase such as "list of lines by product" or "table of kinds (width x
height)" is not a type: the reader cannot tell what to declare. What is in the collection
gets a name of its own first (a structure in `data`, or a closed list of values), and
what the value means, how large it is and its unit go in the description.

Words for sections and columns come from the labels; do not invent headings in the text.

## The source

```
docs/design/modules/source/
  project.json                 title, lang, summary, conventions, history
  modules/MOD-<AREA>-<NNN>.json
```

`conventions` in `project.json` says once what holds in every module, so that no builder
decides it: what a time is and how fine, how the length of a text is counted, how large a
number may be, what "none" means, how an error reaches the caller, what "the caller
guarantees" means, when a log line is written. `{ "name", "what" }` each.

### A module

| Field | What it holds |
|---|---|
| `id`, `name` | `MOD-<AREA>-<NNN>`, and a name people use |
| `status` | `draft`, or `confirmed` with `confirmed_by` and `confirmed_on` as the user reports |
| `component` | The program this module is inside: a component of the system architecture when there is one, otherwise the same words for every module of the same program ("the buyer's app", "the order service") |
| `responsibility` | What the module does, in two or three sentences, and what it leaves to which other module |
| `requirements`, `decisions` | The ids it is there to meet |
| `holds` | Module variables: `{ name, label, type, what }`. An empty list says it keeps nothing |
| `uses` | Modules it calls: `{ module, for }` |
| `stores` | Data it reads and writes directly: `{ name, for }` |
| `outside` | What it talks to outside the program (another system, a file, a device): `{ key, name, what, sends, receives, outcomes, limits }`. `outcomes` lists every way it can come out, the bad ones too: `{ key, label, when }` |
| `data` | Data structures: `{ name, label, what, fields: [{ name, label, type, required, rule }], rules }`. One that another design defines gets `source` and only the fields this module reads or writes |
| `states` | What has a state: `{ name, what, start, values: [{ key, label, what }], moves: [{ from, to, when, by }] }`. A change that is not listed is not allowed. A state is written in the module whose operations change it (`by` names an operation of this module); a change made elsewhere is listed without `by` and says where |
| `values` | Constants: `{ key, label, value, unit, what, requirement }`. A step names the constant; it does not repeat the number |
| `calculations` | `{ key, name, formula, terms: [{ name, label, what }], rounding, examples: [{ given, result }] }`. A worked example at an edge settles rounding better than a sentence |
| `keeps` | Assumptions and constraints that hold for every operation: in what order operations run, what the caller is responsible for, what is always true of the data |
| `unexpected` | Exception handling: what is done when something fails that no step names. A list, one case each: where, what the caller gets, what stays as it was, whether it is logged |
| `operations` | See below |
| `files` | Filled when it is built, by `finish-implementation` |
| `history` | `{ date, change, by }` |

### An operation

| Field | What it holds |
|---|---|
| `key`, `name` | The physical name, and the name as an action ("Put an item in the cart") |
| `summary` | What it does, in a few words, for the list of operations ("Adds a product, or adds to its quantity") |
| `purpose` | Who calls it and when, and what comes of it, in a sentence or two |
| `when` | `{ kind, text }`. `kind`: `call`, `interval`, `event`, `start`, `stop`. A timed operation also says `starts` (who starts the timing, when the first run is), `stops`, and `if_fails` (what becomes of later runs) |
| `called_by` | Ids of what calls it from outside this design (`API-...`, `SCR-...`, `BP-...`). Calls from other modules are not written here: they come from the steps of those modules |
| `callers` | Names of callers that no design of this project describes: another system, a scheduler outside the program. Use it instead of inventing an id |
| `takes`, `gives` | Inputs `{ name, label, type, required, rule }` and outputs `{ name, label, type, what }`. A rule says who checks it: this operation, or the caller |
| `names` | Names made in the steps: `{ name, label, type, what }` |
| `fails` | Errors: `{ key, label, when, then }`. `then` says what the caller gets with it and what stays unchanged |
| `steps` | See below |
| `notes` | What a reader would ask about, one point each |
| `keeps`, `limits` | What is true after it ran (what a test can check), and its limits `{ text, requirement }` |
| `requirements` | The ids this operation carries out |

### A step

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

When the project has no database design, the tables a module reads and writes are
described in `data` of the module that owns them (the one that creates the rows), and the
other modules point to it with `source`. When it has one, name its tables and columns and do not describe them again.

A requirement rarely says everything a builder needs: how a result is rounded, which of
two equal items comes first, at what hour "at night" is, what a second call with the same
input does. These are not new rules, but the builder may not choose them either. Ask the
user; what they answer goes into the step and, when it changes what the requirement
means, to the requirement. What cannot be asked now goes to the decision register, and the
module stays `draft` until it is answered.

The expressions are not a programming language. Write them so that a builder in any
language reads them the same way: comparisons, assignments, the names from the tables.

## How the pieces are joined

Most of what goes wrong between two modules goes wrong at the join. The renderer checks
what it can see:

- A call to a module or an operation that does not exist is refused. So is a call to a
  module that `uses` does not list.
- What `passes` hands over must be what the called operation `takes`, and nothing it
  requires may be missing.
- Every error of the called operation, and every outcome of an external interface, must
  have its handling. In a confirmed module a missing one is refused.
- An API named in `called_by` whose design does not name this module is reported, and the
  other way round.
- A state that is never reached, a constant no step names, a number in a step that is the
  value of a constant, an operation nothing calls, modules that call each other in a ring.

What it cannot see is yours to check: that what is handed over **means** what the called
operation expects (the same unit, the same moment, the same person), and that the sentence
of each step says what its expression does.

## Render

```
python3 <skill-dir>/scripts/render_spec.py docs/design/modules
```

It writes `modules.html` (each module as its design document, the modules grouped by the
program they are inside, an overview, who asks whom as a picture and a table, and the
requirements with the modules that carry them),
`modules.md` and `md/<id>.md`. `--check` validates and writes nothing. Errors stop the
render; warnings are for you to act on or to explain to the user. Do not edit the
generated files.

Then read one operation as a builder who knows nothing of the project would, and ask of
each step: would I have to decide something here? Does the sentence say what the
expression does, no more and no less? Is there a name I would have to look up? If so, find
the answer (in the requirements, from the user) and write it.

Before a module is confirmed, go through it once more for what builders have had to
decide by themselves in designs that looked finished:

- **Each clause of each requirement it cites**: is there a step that carries it out, and
  does the step do what the clause says, not something narrower? ("The member's balance
  goes to zero" is not "the remaining amount of one entry goes to zero".)
- **Each worked example**: follow it through the steps. Does it come out as the example
  says, and with the error the steps would give?
- **Stored or in memory**: an expression that changes what is stored says so (as an
  update or an insert, or in words). One that changes a value in memory is a plain
  assignment. A reader must not have to guess which.
- **Another order**: what happens when the operations that concern the same thing arrive
  in another order than the usual one (the cancellation before the thing it cancels, the
  same call twice, two calls at the same moment)?
- **The edges of a condition**: the value exactly at the limit, the empty list, the item
  that is no longer there, the time exactly on the hour.
- **Every way out**: on each path that ends the operation, has every output been given a
  value, and is it clear whether what was written so far stays (a normal end inside steps
  that take effect together keeps it; an error undoes it)?
- **Against the conventions**: no step does otherwise than a convention of the project
  says (the order in which things are locked, when a log line is written). Where a
  module must differ, the convention says so.
- **Terms**: a word used for something outside the module (the storage, the scheduler,
  the caller) means the same thing everywhere, and `conventions` says what it is.

## When something changes

- **A requirement changed.** `devdocs.py stale` lists the modules that cite it. Read the
  change, update the steps that carry the rule, and add a line to the module's `history`.
- **A module is split or merged.** Keep the ids of what continues, give new ids to what
  is new, and correct every `uses`, `calls` and `called_by` that pointed to the old one;
  the renderer finds the ones you miss.
- **The code turned out differently.** If the code is right, the design is updated and
  the user is told what changed; if the design is right, the code is. Do not leave them
  apart.

## Language

Write in the language of the documents (`lang` in `project.json`). Names of values, codes
and identifiers stay as the code will have them, in backticks. The labels of the page come
from `labels/<lang>.json`; a language without a file gives its labels in `project.json`
under `labels`.

## What not to do

- Do not write code, signatures or class diagrams.
- Do not decide a rule that no requirement states. Ask, and cite what comes of it.
- Do not repeat an API's request and answers here, or a table's columns: name them.
- Do not leave "handle the error appropriately", "as needed", "etc." in a step. They are
  the places where the builder has to guess.
- Do not write a rule or a requirement where a step belongs, and do not name a thing
  after the one case it is used in today.
- Do not confirm a module while a decision it depends on waits.
- Do not write a module design for a part whose work is fully said by the flow of its APIs.
