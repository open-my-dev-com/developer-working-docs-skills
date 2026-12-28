# What a newer version asks of a project that already has documents

`upgrade.py look` turns every note below, for the versions between the one a project's
documents were last brought up to and the one installed, into a piece of work. A note says
what changed, how to find what it concerns in the project, and what to do. Rendering again
is done by `upgrade.py apply`; a note is only for what needs reading, judging or the user's
word.

Write a section for every version, newest first: one bullet per note, starting with a bold
title. A version that asks nothing has the single line "Nothing to do."

When a later version turns around what an earlier note asked, do not delete the earlier
note: put `(replaced in 0.7.0)` right after its title. A project that jumps from before the
earlier version to 0.7.0 or later is then not asked for work the later version undoes; a
project that stops in between still is.

## Next

- **The words of the guide of the common UI design.** Changed: the guide no longer draws its components with the
  words of a shop; without `sample` in `docs/design/ui/source/project.json` it shows words that belong to no
  product. Find: render the common UI design and read the warning about `sample`. Do: take a title, a label and a
  value (and further words as needed) from the requirements and screens of the project, show them to the user, and
  write what they agree to under `sample`. Do not copy the words of the example. A project that gives its own
  `labels` for another language may take `d_entry` out, which is no longer drawn.
- **What the product is shown on.** Changed: `project.json` of the common UI design has `shown_on`, and the render
  warns while it is missing. Do: ask the user what the product is shown on, from how far it is read and how it is
  operated, and record one entry per surface (`what`, `operated_by`). Where the answer shows that the size of type
  or of the controls does not fit, tell the user; a change of a token is theirs to decide. A project with its own
  `labels` adds `shown_on`; until then the English word is shown.
- **Components of the project's own.** Changed: `components.json` takes kinds the project names, and a screen
  places them as items. Find: screens where a `display` item, an `area` or a note stands for something none of the
  built-in kinds is. Do: nothing unless the user wants it. With their word, list the component in the common UI
  design (`references/components.md` there), render it, and give the items that kind.
- **The size of a frame.** Changed: a frame of the common UI design may give `width` and `height`. Find: frames
  whose screens all give the same `width` and `height`. Do: with the user's word, move the size to the frame and
  take it off the screens; the mock-ups stay the same.
- **Surfaces that differ.** Changed: a frame of the common UI design may give `font` (`size`), `shape` and
  `"scroll": false` for its own surface. Find: `shown_on` with more than one surface, read from different
  distances or operated differently, while every frame is drawn with the same type. Do: show the user the mock-up
  of one screen per surface and ask whether the type and the controls fit that surface; write what they decide on
  the frame (`references/frames.md` of the common UI design) and render both documents. Where the render then warns
  that a screen holds more than a surface that does not scroll, tell the user; what leaves the screen is theirs to
  decide. Nothing changes for a project that gives none of these, except that the gaps of a stage and an area
  follow `shape.space` where it is not 4.

## 1.1.4

- **The list of the unit test specifications.** Changed: the row of a specification shows the points of its
  purpose. Do: nothing; the list is written again with the index.
- **Code sets in the module design.** Changed: a module points to a code set with `code_set`, and the code
  definitions list modules under the uses of a set. Module designs render as before. Find: modules that name a
  code set in words, in a `type`, a `rule` or a description. Do: with the user's word, give each such value
  `"code_set": "<key>"`, render the module design and then the code definitions, and run
  `devdocs.py seen module <id>` once for each confirmed module that now points to a set; until then `stale` lists
  it as not recorded. Where a data structure is a table of the database design, `source` written as the key of the
  entity is checked; text in words stays valid. A project with its own labels for the code definitions adds
  `in_modules`; until then the English word is shown.
- **Fields no render reads.** Changed: a render warns about each field of its source that no script reads. Find:
  render each document once (`--check` is enough) and read the warnings "is not read by this render". Do: each
  names content that has never been on the page. With the user, give the field the name the references of the
  skill give (the warning often says which was meant), or, when it is kept on purpose for a customer's format,
  rename it to start with `_`. Do not delete what the field holds to quiet the warning.
- **Unit test specifications and the module design.** Changed: a specification names its modules and operations
  under `modules`; one that names a module in `target` only renders as before with one warning. Find: the unit
  test specifications whose render gives that warning, in a project with a module design. Do: with the user's
  word, add `modules` with the id and the physical names (`key`) of the operations from the module design, a
  history entry, and render; then render the module design once so that its pages list the specifications.
  Until then `devdocs.py untested` lists the module as named by no specification. A project with its own labels
  adds `modules` (unit test specification) and `unit_tests`, `unit_tests_none` (module design); until then the
  English words are shown.

## 1.1.3

- **The menu of the document page.** Changed: the pages of one document fold, and a box finds a document. Do:
  nothing; the page is written again with the index.
- **Lists of the test specifications.** New: `docs/test/unit/unit.html`, `docs/test/integration/integration.html`
  and `docs/test/system/system.html`, written with the index when there are specifications. Find: a file of one of
  these names that the project already has. Do: tell the user that it is left as it is and that the list of that
  kind is therefore not written; they decide whether to rename their file.
- **Unit test specifications.** Changed: the source has `target`, `purpose`, `setup`, a title for each case,
  rows with `value` and groups with `choice`; the summary and plain case codes still render. Find: the
  specifications under `docs/test/unit/`; render one and read the warnings (no title, no purpose, no target, a row
  that holds several values). Do: ask the user whether to bring them to the present form now or as each one is
  next changed. Bringing one over is the work described in the skill's `references/updating.md`, "A spec written
  in the earlier form": the marks stay, the rows are taken apart. Do not do it without the user's word; a
  specification with many cases takes a while.

## 1.1.2

- **An agreed requirement with a question waiting on it.** Changed: the requirements no longer render while a
  requirement has the status `agreed` and a question of the decision register still waits on it. Find: render the
  requirements with `--check`; each such requirement is named with the items that wait. Do: for each one, look
  at the waiting item with the user. If it is still open, set the requirement to `reviewing` with a history entry
  that says so. If it was answered and the register was not brought up to date, settle the item with
  `track-decisions`. Do not take the item out of `decisions` to make the render pass.
- **Values the design can set.** Changed: they are not items of the decision register. Do: look through the
  waiting proposals with the user for ones that only ask to approve such a value (rows on a page, a date format,
  a default order, a time limit). For each the user agrees with, write the value into the design it belongs to
  and withdraw the item, or make it void if it was never a question for the project.

## 1.1.1

- **Void numbers in the decision register.** New: `--void` of `track-decisions`. Do: look through the withdrawn
  items of the register with the user for ones that were never a question for the project (a title such as
  "void" or "cancelled number", a bundle of values to approve, a matter of one person). Ask which of them are to
  be made void, and make those void with the command; the texts are written anew, with the user.
- **Links inside the requirements page, and the page that lists the documents.** Fixed: a link from one requirement
  to another shows it; the name and the button of the page that lists the documents follow a link. Do: nothing to
  ask. The pages take it when the upgrade is applied.

## 1.1.0

- **The rules reach every agent.** Changed: the blocks of the rules and the project facts go into `AGENTS.md`; a
  render says when an agent of the folder does not get them. Do: render the working rules and the coding rules
  where the project has them, and read the warnings. Where one says that a `CLAUDE.md` or a `GEMINI.md` does not
  take `AGENTS.md` in, show the user the line `@AGENTS.md` and add it when they agree. A block that is in
  `CLAUDE.md` in a project without `AGENTS.md` comes up in `upgrade.py look` as a piece of work of its own, once:
  ask the user whether another agent works on the project too, move the block on a yes, skip with the answer on a
  no.
- **The decision register is newest first.** Changed: the order of every list of the register, and a control for
  the order on the page. Do: nothing to ask. The page takes the new order when it is rendered again.
- **Ids without a largest number.** New: `ids.py` in `find-dev-docs` (`check`, `widen <KIND>`). Do: nothing in
  the documents. Run `ids.py check` once; where it reports a kind with two widths, show the user and bring it to
  the wider one with the command it names.
- **Ids in a page are links.** Changed: the pages under `docs/` get links from an id to its place when the index
  is written. Do: nothing to ask. The pages take the links when the upgrade is applied.

## 1.0.0

- **First public release.** Changed: the license (Apache License 2.0) and the version number. Do: nothing in the documents, and nothing to ask.

- **How a history entry is worded, and several lines as a list.** Changed: an entry of a change history says what
  is different in the document, not what was done; a change of several lines (a heading line, then lines that
  start with `- `) is shown as headings with a list under each. Do: nothing to ask. Entries written before stay
  as they are; reword one only when the person asks.

## 0.11.1

- **A limit on the room of the work log.** Changed: the work log takes up to 50 MB unless the person sets another
  limit; the oldest days go first. Do: nothing to ask. Where a work log is kept, say in one line that it now has
  this limit and how to change it (`worklog.py set --keep yes --mb N`).
- **A name of their own for each person.** Changed: entries are recorded under the name a person gave for the
  computer they work on, else the one git has; a role or a tool is no name. Do: run `devdocs.py who`. When no name
  is known, ask the user once and record it with `who --set`. When it reports entries that name a role or a tool,
  ask the user once whether those entries are theirs; with a yes run `who --fix` and render the documents again.

## 0.11.0

- **No record of a conversation; a work log for those who want one.** Changed: a conversation with the assistant
  leaves no record under `docs/meetings/ai/` and no transcript. What is decided goes straight into the requirement
  or the decision register with the conversation as its source (`kind` `interview`). A person may keep a work log
  under `.ai/work-log/`. Do: nothing in the documents. Records under `docs/meetings/ai/` and transcripts under
  `docs/local/` stay as they are; entries that name them keep naming them. A file
  `docs/local/meetings/ai/.recording.json`, when it is there, is a leftover of an open recording: remove it. The
  session start asks the person once whether a work log is kept; that is the only question of this note.
- **The standing rules are handed over in three parts.** Changed: the plugin runs three hooks at a session start
  where it ran one. Do: nothing in a project that uses Claude Code or Codex. Where the hooks are set by hand (Gemini
  CLI, `.gemini/settings.json`), tell the user that two lines are to be added and show them from the README.

- **The block of the rules names the rules from the folder of the project.** Changed: the block for agents no
  longer depends on how the command named the rules folder. Do: nothing to ask where nothing is said. Where the
  render still says that a rules file holds an older block, the block in it was written with an absolute path or
  the rules did change: show the user the new block and write it, as the remark says.
- **What is called open is registered.** Changed: a point the agent calls open in the conversation gets an item of
  the decision register in the same turn. Do: nothing in the documents, and nothing to ask.

## 0.10.3

- **What can be asked for, in `docs/README.md`.** Changed: the README of a project lists every skill with a sentence
  to say and whether that document is here. Do: run `devdocs.py readme`. When it says the file was left alone
  because people changed it, tell the user in one line what would be added and ask once whether to add it; with a
  yes, run it with `--add`.
- **Requirements in groups, in the test specifications.** Changed: the system, integration and acceptance test
  specifications find requirements in a subfolder of their area. Do: nothing to ask. A test specification that
  could not be rendered because a requirement "is not in this project" renders now; render it again.

## 0.10.2

- **Proposed rules stand in the decision register.** Changed: a rule of the coding rules or the working rules that
  is proposed and not agreed names a proposal of the decision register. Do: where the render says that nobody is
  asked about a proposal, register one proposal for the rules of each topic with `track-decisions` and list its id
  under `decisions` of those rules. Do not ask the user about each rule during the upgrade; the items wait in the
  register like every other proposal.

## 0.10.1

- **An upgrade does not ask again.** Changed: a remark of a check that the user left as it is at one upgrade is
  recorded, and the next upgrade lists only remarks that are new. A note that only says what can now be written asks
  nothing. Do: nothing in the documents, and nothing to ask. A document the user said to leave at the last upgrade
  is shown as skipped with that reason; the remarks that are left after this upgrade are the ones recorded.
- **Flowcharts and diagrams drawn whole.** Changed: the flowchart of an operation is as wide as what is in it, and
  labels of an architecture diagram, of a business process flow and of the ways between screens have room between the boxes. Do: nothing; the pages are rendered again by the upgrade.
- **Numbers in the flowchart.** Changed: each shape of the flowchart of an operation carries the number of its step,
  and the check says so when the words of a step do not fit its shape. Do: where it says so, write `flow` for that
  step in a few words (a verb and what it is done to; a question for a step with a condition). This is wording of the
  chart, not a decision, so it is not a question for the user.
- **A type is written as a type.** Changed: the module design check says so when a `type` reads as a description.
  Do: where it says so, write the type in a fixed form (`list<T>`, `map<K, V>`, `T[][]`, or the types of the language
  the conventions name), give what is in a collection a name of its own, and move the rest to the description. This
  changes how a type is written, not what was decided, so it is not a question for the user.

## 0.10.0

- **Module design.** Changed: there is a document for the inside of a program (`write-module-design-html`, under
  `docs/design/modules/`). Do: nothing in the documents, and nothing to ask. Say in one line that the document
  exists. What the project wrote elsewhere stays where it is; it moves only when the user asks for it.

## 0.9.1

- **Recording of a discussion.** Changed: its limit runs from the last message, and a turn that is not recorded is
  said. Do: nothing in the documents.
- **Priority.** Changed: a requirement is agreed with or without a priority, and nobody is asked for one. Do:
  nothing in the documents. Do not remove a priority that is there.
- **What the user said is decided.** Changed: a wish of the person who decides is a decision and an agreed
  requirement. Do: look for what the user already told you they wanted and that was left waiting for a second yes:
  discussion sections still marked `[draft]` that the user has seen, requirements `unreviewed` or `reviewing` that
  the user themselves asked for, items of the register that wait although the record holds the user's answer. Settle
  them from what the user said, and tell the user which ones and how. Leave waiting what you proposed and they did
  not speak to.

## 0.9.0

- **Any kind of software.** Changed: screens can be placed on a stage, frames can be bare, an API can be reached by
  another transport than HTTP, the architecture has client programs, libraries and distribution. Do: nothing in the
  documents, and nothing to ask. Say in one line what can now be written. What is written stays as it is; it changes
  only when the user asks for it.

## 0.8.3

- **Lookups.** Changed: `devdocs.py requirements` and `--brief` of the database design and the business processes
  print what the documents hold. Do: nothing in the documents.

## 0.8.2

- **Database design, waiting decisions.** Changed: the page lists waiting questions and waiting proposals apart, each
  under its id. Do: render the database design again. Nothing in the source changes.
- **Working files.** Changed: working files are removed when their work is applied; `devdocs.py tidy` reports and
  removes. Do: run `devdocs.py tidy`. For each thing it says stays, do what it waits for (apply the answers, finish
  the survey, finish this upgrade) or ask the user; for a folder no job names, check whether its result is in the
  documents and remove it by name if so. An answer that names an item no longer in the register comes first: find
  where the item went and apply the answer there. Do not remove anything `tidy` does not call finished without asking.
- **Answers are applied, not asked again.** Changed: how an answer to an item of the decision register is applied
  (track-decisions, "Answers given on the page"). Do: go through the waiting items of the register. Where the
  `progress` of an item records an answer the user already gave and says the item was asked again, the user has
  answered: apply that recorded answer now by the rule of today (decide what their words leave to you, look up what
  can be looked up, record what you decided and why), and move the item out of waiting. Do not wait for a second
  answer. Keep an item waiting only when the recorded answer contradicts a settled decision or needs a fact nobody
  but the user has, and say which. Tell the user which items you settled this way and what you decided in each.
  Where an item went back to the user in a chat thread and is still open there, put the open point into the item.

## 0.8.1

- **Plans of jobs, corrected.** Changed: names in any language, marks from several workers, `.gitignore` only on a
  command. Do: when `.ai/plans/` holds a file named `.json` or `.json.md`, it is a plan whose name was lost: read it,
  tell the user what job it was, start it again under a name if it is unfinished, and remove the two files.

## 0.8.0

- **Jobs that survive a stop.** Changed: long jobs keep a plan in `.ai/plans/`, which is kept out of version control. Do: nothing in the
  documents. Tell the user that from now on a job that stops in the middle is taken up again by the next session.

## 0.7.6

- **Order on the navigation page.** Changed: pages of a document stand under it. Do: nothing; the index is written
  again when a session starts or a document is rendered.

## 0.7.5

- **The situation in short statements.** Changed: `context` of an item of the decision register is a list of short
  statements. Do: render the decision register and read the remarks. For each waiting item named, rewrite `context`
  as a list, one fact per entry, one sentence each, keeping every fact (track-decisions, `context`). Items that are
  settled are left as they are.

## 0.7.4

- **The index after every render.** Changed: a renderer writes the index again when it has written a document. Do:
  nothing beyond rendering.

## 0.7.3

- **Rules written as rules.** Changed: `rules` of an item says what the item accepts, short, without file names or
  how the code checks it. Do: in the screen designs, rewrite rules that name files or functions or explain which
  layer checks what (write-screen-design-html, "Write the rule, not the report of how you found it"). Move what
  looks wrong or undecided into the decision register as questions and name them in the item's `decisions`.

## 0.7.2

- **Rules of typed items on built screens.** Changed: every item a user types into on a built screen states its
  rules, read from the code. Do: render the screens and read the remarks. For each item named, read the checks of
  the form, what the server accepts and the column, and write the rules with their source; write "no limit in the
  code" where that is the case; where form and server differ, raise it with the user.

## 0.7.1

- **Where a decision lives.** Changed: what the user decided is in the decision register or the requirements, not
  only in the discussion record. Do: read the discussion records for what the user decided. For each decision, check
  that the register holds it as settled (settle the waiting item it answers, or add it) and that the requirements and
  designs it changes say so; correct `basis` lines that name only a discussion record for a decision.
- **Steps of actions.** Changed: the skill says when an action needs `steps`. Do: in the screen designs, find actions
  that open another window or a service of another company, change several items, or can end in more than one way,
  and that have only `does`; write their steps (write-screen-design-html, "When an action needs its steps"). Ask the
  user where the code or the requirement does not say what happens.
- **Marks and the navigation page.** Do: render the screens and the index again.

## 0.7.0

- **The project draws its own parts.** Changed: components and frames are drawn from parts; a project may give its
  own in `source/kit.html` of the common UI design. A select is no longer the browser's own control. The style sheet
  is new: render the common UI design before the screens. Do: render both. When the product is built, go through
  what its mock-ups still draw differently from the product (parts recorded with `at: none`, differences noted in
  `basis` or `use`, rules in `extra.css` that work around a missing shape) and write the parts that close them
  (define-ui-design, "The kit"); take out the workarounds; render again and show the user the reference screen beside
  the real page. In `extra.css`, a rule that styled the browser's select (`appearance`, a background image as arrow)
  is replaced by `--ui-select-arrow`. When the product is not built, nothing beyond rendering.

## 0.6.3

- **Answered items show on the decisions page.** Changed: an item answered on the page is marked where it is listed.
  Do: nothing beyond rendering the decision register again.

## 0.6.2

- **Whose proposal it is.** Changed: a value or option the agent came up with is recorded as proposed by the AI
  assistant; "asked for by the user" needs a record of their words; a built product keeps its own colour and
  typeface. Do: in the common UI design of a built product, find tokens without `from` whose value differs from the
  product (primary colour, typeface). Where no discussion record shows the user asked for the change, put the
  product's value back with its source, correct any `basis` line that says the user asked for it, render, and tell
  the user in one sentence what was taken out. Do not ask the user to choose.

## 0.6.1

- **Icons of any library.** Changed: `source/icons.json` of the common UI design takes `style` (`stroke` or `fill`)
  and `view_box`. Do: when the project has an `icons.json`, check both against one icon file of the product's
  library and set them if the library draws filled shapes or in a square other than 24. Otherwise nothing.

## 0.6.0

- **Mock-ups that look like the built product.** Changed: `shape.control_height`, `look` of card, badge and table,
  `source/extra.css`, the product's own icons (`source/icons.json`), and screen blocks for a search panel that folds, the row above a list, a tree, sortable
  columns, wide form fields and a dialog with note and close mark. The style sheet is new: render the common UI
  design before the screens. Do: when the product is built, set these from the product's code (define-ui-design,
  "When the product is already built" and "Components"), then draw one built screen as the reference
  (write-screen-design-html, "When the screen is already built") and show the user the mock-up beside the real page.
  Every built screen gets `built.parts`, the list of what it shows read from its code; the renderer refuses a
  built screen without it. Go on to other screens only when the user says the two look alike. When nothing is built, render again; nothing
  else.

## 0.5.0

- **Answering on the decisions page.** Changed: waiting items can be answered on the page through a small server on
  the user's own computer (track-decisions, "Answers given on the page"). Do: after the documents were rendered again,
  tell the user that this exists and how to ask for it; nothing else.
- **Screens of a built product.** Changed: a screen that is already built is read from its code and recorded with
  `built`; the common UI design of a built product takes its values from the code, with the file named in `from`, and
  may give `shape.nav_width` and `shape.header_height`. Do: when the product is built in full or in part and screen
  designs or a common UI design exist, go through them as the two skills now say (write-screen-design-html, "When the
  screen is already built"; define-ui-design, "When the product is already built"): read the code of each built
  screen, correct what the design made up, add `built`, and tell the user every difference found. When nothing is
  built, there is nothing to do.
- **Frames shaped like the product.** Changed: an `app` frame takes `layout`, `current`, grouped menu entries, icons,
  `header` and `page_tabs`; actions take `icon`, inputs take `lead`, a table takes `actions_at`. The style sheet
  (`ui.css`) is new, so the common UI design has to be rendered before the screens. Do: render the common UI design,
  then the screens. When the product is built, read its layout from the code and set these fields in `frames.json`
  so that the frame looks like the product (define-ui-design, "Frames"), give the row actions and the menu their
  icons where the product has icons, and render both again. Show the user one mock-up beside the real page.
- **`docs/README.md`.** Changed: the session start writes it once when it is missing. Do: tell the user it is there;
  when the documents are not in English, Korean or Japanese, translate it.

## 0.4.2

Nothing to do.

## 0.4.1

Nothing to do.

## 0.4.0

- **Names in the documents.** Changed: entries carry the name of the person working, not the
  name of the AI tool. Find: `devdocs.py who` (find-dev-docs) says how many entries name a
  tool. Do: with the user's word, `devdocs.py who --fix` puts their name there. Where several
  people worked on the project, ask first who made which entries.
- **Questions in the decision register say why they are questions.** Changed: a question
  carries `context` (what is known and from where, how it works today, what waits for the
  answer) and, when the answer is a choice, `options` with what follows from each. Find: the
  check of `docs/decisions` warns about each waiting question without context. Do: for each,
  write the context from the record of the discussion or the requirement it came from, and
  turn a yes-or-no question into named choices (track-decisions). Ask the user where you
  cannot tell; do not invent a reason.
- **Business requirements come before functions.** Changed: extract-requirements settles what
  the business needs in an area first and records for each function read from code which
  business requirement it serves. Find: the
  areas under `docs/requirements/source/` whose requirements have a source of kind
  `implementation` and among which none has the category `business`. Do: for each such area,
  go through step 1 of extract-requirements with the user (who does which work with it, what
  it is for, which rules it must keep), write the business requirements, and link the existing
  requirements to them. Show what serves no business requirement and what none serves.
  Nothing is deleted.
- **Ignored files that were archived.** Changed: a file version control ignores is archived to
  `docs/local/archive/`. Find: files under `docs/archive/` that came from an ignored place
  (`archived.files` in `docs/devdocs.json` names where each came from; `git check-ignore` on
  that path tells). Do: tell the user which ones show up to be committed; moving them to
  `docs/local/archive/` is theirs to decide.
- **A page to move between the documents.** Changed: `docs/index.html` is written with the
  upgrade. Do: tell the user where it is; nothing else.

## 0.3.0

- **What the project had before.** Changed: the setup inspects a project's own instruction
  files, skills, rules, hooks and documents and has the user decide about each. Find:
  `docs/devdocs.json` has no `existing` entry. Do: run `init.py inspect` (init-dev-docs) and
  go through the findings with the user as that skill says.
