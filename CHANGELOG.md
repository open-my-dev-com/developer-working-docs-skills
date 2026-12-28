# Changelog

The version is the one in the plugin manifests (`python3 tools/version.py`). Users who installed the plugin
receive a change when the version changes.

## Next

- The guide of the common UI design shows the project's own words. It drew every component and frame with words of
  the plugin ("Order list", "Order number"), the same in every project. `sample` in `project.json` gives the words
  now, taken from the requirements and the screens of the project and agreed with the user. A word that is left out
  is drawn with one that belongs to no product ("Title of the screen"), in all thirteen languages, and the render
  warns while the title, the label or the value is missing. (#28)
- A project lists components of its own. `components.json` took nineteen kinds, those a form and a list are made
  of, and refused any other, so a product made of other things could not write them down. An entry under a kind
  the project names has a `name`, the rule for its use, what a screen gives it (`takes`) and a `sample`. It is drawn
  by a part of that name in `kit.html`, and as a box with its name while it has no part. A screen places it as an
  item of that kind, gives it what it takes under `with`, and says in `io` whether it is given or read. (#28)
- A frame gives the size of its surface, `width` and `height`. The size came from the kind of frame, so a product
  with another display repeated its size on every screen. The mock-ups of the screens in the frame are drawn at that
  size and the guide shows it. The picture of a frame in the guide shows only components the project lists, or the
  ones the frame names under `sample`; it showed a table, a card and a save button in every project. (#28)
- `shown_on` in `project.json` records what the product is shown on and how it is operated, one entry per surface.
  The skill asks this first and takes no kind of product for granted; the render warns while it is missing. The
  limits of the tokens are wide enough for a display read from across a room and for a small panel (body text 6 to
  96 px, where it was 12 to 20), and still refuse a slip of the hand. `tools/ui_of_the_project.py` checks all of
  this with a display that nobody operates. (#28)
- A product that is shown on surfaces that differ gives each frame the type and shape of its surface. There was one
  size of type for the whole product, so a desk screen and a display read from across a room could not be in the
  same design. A frame takes `font.size` and the values of `shape` that differ; colours, typeface and components
  stay the product's. The style sheet carries the rules of a frame under the class of that frame, each right after
  the rule of the product it stands for and weighing the same, and the mock-ups of the screens in the frame are
  drawn with them. `"scroll": false` says that a surface shows only what fits: the mock-up is cut at its height and
  the screen design warns when a screen holds more. (#28)
- Found by drawing one product on five surfaces and looking at the pictures: the guide cut the picture of a frame
  larger than the page and now draws it whole, made smaller; a dialog and a toast kept the width of a desk screen
  however large the type and now follow it; a `details` block takes `"labels": false` for items that name
  themselves; a stage that is all a frame without menus holds reaches the edges of the surface; the gaps of a stage
  and an area follow `shape.space`; and the number of an item in a mock-up grows with the type around it, where it
  could not be read on a large surface. (#28)

## 1.1.4

- The list of the unit test specifications says what each one verifies. Its column was empty for a specification
  in the present form, which has a purpose in place of a summary, and the search of the page, which says it finds
  by what a specification verifies, found nothing by it. The row shows the points of the purpose now.
- The integration, system and acceptance test specifications accept a module of the module design under
  `verifies`, check that it exists and show it by its name. A module id was refused, so a project without screens
  or APIs could not say which modules an integration test is about. The error for a wrong id names every kind
  that is accepted, and an acceptance test also warns about a module or an operation scenario id written in a
  step. (#18)
- The code definitions count the module design. A code set that only a module uses was shown with "No design
  points to this set yet", and the render warned about it. The uses of a set also list each module, data
  structure and field that points to it, with a link to the module. `devdocs.py stale` reports a confirmed
  module when a code set it points to changed afterwards. (#17)
- A module points to a code set with `code_set`, beside `type`, on a variable it holds, a field of a data
  structure, an input, an output and a name made in a step. Until now a set could be named in words only, so a
  wrong name passed and the module could be confirmed with it. A set that is not in the code definitions is
  refused, and the page shows the set and its codes under the type. A data structure whose `source` is the key of
  an entity of the database design is compared with it: an entity or a column that is not there, or a code set
  that differs, is a warning. Names are compared without regard to case and separators. (#20)
- Every render names a field of its source that no script reads, with the file, the place in it and the name that
  was probably meant: "field 'stepz' is not read by this render and is not shown; did you mean 'steps'?". Until
  now only the requirements did; elsewhere a misspelled field passed and its content was missing from the page.
  It is a warning and changes nothing on the page. Names the author chooses (ids, codes, arguments of a resource,
  example bodies) and fields another skill keeps in a document are left alone, and so is a field whose name
  starts with `_`, which is how a field kept only for a customer's format is named. The known names are taken
  from the scripts themselves, so there is no list to keep. (#19)
- The environment design shows `version_basis` of the tool. The new check found it in the example: written,
  and never shown.
- A unit test specification names the modules and operations it tests under `modules`
  (`[{ "id": "MOD-ORD-002", "operations": ["may_cancel"] }]`). In a project with a module design, a module that
  is not there or was retired and an operation the module does not have are refused. `devdocs.py untested` lists,
  after the requirements, the modules and operations that no unit test specification names. The page of a module
  lists the specifications that name it, and the list of the unit test specifications is found by module id. A
  specification that holds a module id in `target` only renders with one warning that says what to write. (#21)

## 1.1.3

- The menu of the document page folds the pages of one document. A project with a hundred test specifications had
  a hundred lines in the menu, one under the other, and every document after them was out of sight. Now the pages
  of a document (the screens, the specifications of one kind of test, the processes) are one line with their
  number that opens on a click. A list of more than 8 starts folded; the list that holds the page on show opens
  for it; what the reader opened or closed is kept in the browser. A box above the menu finds a document by its
  number, its name or its path. The four kinds of test stand in the order they are run in.
- A list of the specifications for the unit, the integration and the system test, `docs/test/<kind>/<kind>.html`:
  one row per specification with what it verifies, its number of cases, its last change and who made it. It can be
  searched and sorted. The menu showed names only, so with many specifications there was no place to look them
  over. The index writes it from the pages; nobody keeps it. The acceptance test has its overview already.
- A unit test specification holds its data as structure. An object is a group with a row for each attribute (its
  name and its value side by side), a list a group with a group for each item, and what several cases share is
  written once. Until now the render warned for every case when a group had more than one row marked, which is
  what a group of attributes always has, the skill said to resolve every warning, and its rules said that the
  values of an input are rows of which a case marks one and that a long sentence is still one row. An agent
  therefore put a whole list of objects into one row, and a second row repeated it with two more objects.
  - Only a group marked `"choice": true` is checked for one value a case, and the page marks it.
  - A row that holds several values or statements in one text is what is warned about now.
  - Each case has a title that says what it is there for, shown in a list and on the head of its column.
  - `target` names what is under test apart from the title; `purpose` and `setup` take the place of the summary.
  - The example is an order with items and a coupon. A specification in the earlier form still renders, and
    the render says what it lacks.

## 1.1.2

- The long SKILL.md files are split. The steps, the standing rules and the pointers stay in SKILL.md; what a
  step needs (the fields of the source, the layout, what to do when a requirement changed) is in a file under
  `references/` that the step names. The 28 SKILL.md together went from 593,000 to 336,000 characters. An agent
  keeps the SKILL.md of every skill it used for the whole session and gets them again after each compaction, so
  a long session lost a large part of its context to them. The wording of what moved is unchanged.
- A requirement that is agreed while a question of the decision register waits on it no longer renders. It was
  a warning, and the skill said both "a wish of the person who decides is agreed" and "a requirement with a
  question waiting on it is reviewing", so an agent that recorded an answer set the requirement to agreed while
  another question was still open. Now the status is `reviewing` until the last question on it is answered. A
  waiting proposal on an agreed requirement stays a warning: until it is answered the requirement holds as it is.
- A value the design can set is not an item of the decision register: rows on a page, a date format, a default
  order, a time limit. The rule against a list of values to approve said "one item for each matter that is
  left", and an agent then added one proposal for each value. The test is in the skill and in the standing
  rules: if a wrong value is put right by changing one line of the design, it is not an item.
- The requirements render names a field it does not read ("field 'acceptance_criteria' is not a field of a
  requirement and is not shown; did you mean 'acceptance'?"). Such a field was skipped without a word. A
  `related` written as a list of ids ended in a traceback; it is refused with a message that shows the form.
- `tools/skill_files.py` checks that every file under `references/` is named in its SKILL.md and that a long one
  has a table of contents.

## 1.1.1

- A number of the decision register can be void (`--void`). An item that should not have been one (a list of
  values to approve in one go, a matter of one person) was withdrawn or deleted: withdrawn left the wrong
  question standing, deleting left a hole in the numbers. A void number keeps its number and three texts written
  anew (what it was about, why it was wrong, what is done instead) and loses everything that was asked. It is
  not counted, and a document that cites it does not render until the citation is taken out.
- What may be an item is said: one matter to an item, not what a requirement answers, not what differs from
  person to person, no name of a person in it. In the skill and in the standing rules.
- In the requirements page, a link from one requirement to another now shows it. The page followed an address
  only when it was opened, so a link inside the page (new in 1.1.0) changed the address and nothing else.
- In the page that lists the documents, the name and the "open in a new tab" button follow a link that leads from
  one document to another. They changed only when a document was picked in the menu, so after such a link they
  still named the document before.

## 1.1.0

- The rules and the project facts go into `AGENTS.md`, whichever agent writes them. Which file to use was left to
  the agent, so a project worked on with Codex could get a `CLAUDE.md`, which Codex does not read. The reference
  also said that Claude Code reads `AGENTS.md` only through an import; it reads it by itself where the folder has
  no `CLAUDE.md` (read at the documentation of each product, linked in `references/hosting.md`).
- A render and `agents --write` of the working rules and the coding rules say which agent does not get the block:
  a folder with a `CLAUDE.md` that does not take `AGENTS.md` in with a line `@AGENTS.md`, a folder set up for
  Gemini CLI whose `GEMINI.md` or settings do not name it, a block that is in `CLAUDE.md` only next to an
  `AGENTS.md`.
- An upgrade asks once about a project whose rules are in `CLAUDE.md` (or `GEMINI.md`) and that has no
  `AGENTS.md`: whether another agent works there too. A render cannot know that, so it stays silent. The answer to
  leave it is recorded and not asked again.
- The decision register lists the item raised last first: under Waiting, in the list of all items, in the
  Markdown and in `--waiting`. The lists followed the source, which grows downwards, so what was just asked was
  at the bottom. The page has a control for the order: newest first, oldest first, and under Waiting the day an
  answer is needed by. Waiting items were ordered by that day before; it is now one of the orders to choose.
- The number in an id has no largest value. Every kind takes three digits or more (two where it took two); a
  process, a rule and a build step were fixed at three and stopped at 999, the others at 9999. When the next
  number no longer fits, the skill that gives out ids stops and names `ids.py widen <KIND>`, new in
  `find-dev-docs`: it gives every id of the kind one more digit (001 becomes 0001) in file names and in every
  document, keeps a copy of each file as it was, lists the ids in files outside the documents without changing
  them, and the count goes on at 1000. `devdocs.py impact` takes an id in the old width.
- An id of another document is a link in every page of the documents: a requirement, a decision, a process, a
  screen, an API, a module or a scenario named in a page leads to the place of that item. The index adds the
  links after each render, so no renderer and no source changes. Only an id whose place exists is linked, and
  never inside another link, a script or the heading of a page. An item of the same page is linked too (one
  module naming another), except inside the item itself.

## 1.0.0

- First public release, under the Apache License 2.0 (`LICENSE`, `NOTICE`). The skills are those of 0.11.1 with the
  changes below.
- The README says that the skills are still being improved and where to report a problem.
- A rule for how an entry of a change history is worded. No skill said it, so entries told what the agent did
  ("moved the draft over and wrote 17 modules") where the document needs what is different now. The standing rules
  now say: a short phrase without a verb of doing, one word for a new document, changes grouped by kind with their
  ids, a changed value as before → after, the reason in the fields for the source.
- A history entry of several lines is shown as headings with a list under each. The text of a change may hold
  line breaks: a line that starts with `- ` is an item, any other line is a heading over the items after it. One
  line is shown as before. In the thirteen documents whose history takes one text for a change; the documents that
  take a list of changes showed a list already. The Markdown output keeps the lines.

## 0.11.1

- The work log has a limit on the room it takes. It had a number of days only, so a log kept for good grew without
  end, and a day into which long texts were pasted could be large whatever the days. The whole log now takes up to
  50 MB unless the person sets another limit (`worklog.py set --keep yes --mb N`, 0 for none). When a session starts,
  days older than the days chosen are removed first, then the oldest days while the log is past its limit. The file
  of today is never removed. `status` shows the room taken and the limit.
- Entries carry the name of a person, the same before and after version control is set up. The name was the one
  git has, and without git the one who set the project up. So before git was set up an entry could carry whatever
  was written at the setup, a word for a role such as "developer" included; on a team the one who set up was
  taken for everyone without a git name; and the name changed the day git got one. Now each person has a name of
  their own for the computer they work on (`docs/local/person.json`, not committed; `devdocs.py who --set NAME`).
  It is used first and stays; without it the name git has is used; without either the person is asked once.
  A word for a role or the name of a tool is refused as a name, at the setup too. Subversion is not asked for a
  name: it knows who committed last, not who sits here. `who --fix` fills entries that hold a role or a tool.

## 0.11.0

- The standing rules reach the agent. A session start handed the whole index with all standing rules to the agent
  in one piece, about 13,000 characters in a small project. Claude Code caps what one hook hands over at 10,000
  characters and shows only the first 2,000 of what is longer, without telling the agent to read the rest. So the
  rules at the end of the index (what the user says is decided, what is open goes to the register, how to ask, and
  the others) did not reach the agent in a session that used no skill. The index is now handed over in three parts,
  one hook each, each inside the cap; what the session must be told comes first, and an index that is too long is
  cut at a section with where the rest is. Users of Gemini CLI add two lines to their hook settings (README).
- A work log in place of discussion records. A conversation with the assistant is working talk and no longer
  leaves a record under `docs/meetings/ai/`, and no transcript is opened or closed: what the user decides goes
  into the requirement or the decision register in the turn it is said, with the conversation as its source, and
  what is open goes into the register. Meeting notes are for meetings between people. So that a session that ends
  without warning does not lose what was said, each person may keep a work log: every turn of their sessions, word
  for word, one file a day under `.ai/work-log/`, never committed and never a source. They are asked once whether
  to keep one and for how many days; older days are removed. `worklog.py` of `find-dev-docs` sets, shows and
  searches it. Records and transcripts of earlier versions stay where they are and stay valid.

- The rules give the same result however their folder is named. The block of the working rules and of the coding
  rules that is written into a rules file of an agent named the rules document by the path the command was given.
  Run with an absolute path, as the upgrade does, the render said that the block in the file was older than the
  rules although nothing had changed, and `agents --write` put one person's absolute path into a file the team
  shares. The path is now always the one from the folder of the project.
- `docs/README.md` shows a test specification as written. It looked for a page directly under `docs/test/<level>/`,
  and a specification lies in a folder of its own below it. A document now counts as here when its folder holds a
  page or a source at any depth; the working rules are not counted as here because the coding rules are, and
  material for a meeting, which is kept in a folder that is not shared, shows no state.
- An expression of a step is not broken at a `;` inside a quoted text.
- What the agent calls open is in the decision register. The agent could say in the conversation that a point was
  still open and leave it there: the rule to register spoke of documents, not of what is said. Now the index every
  session reads, and the decision register skill, say to add the item in the same turn and to name its id, in a
  remark in passing and in the list of open points at the end of a piece of work alike.

## 0.10.3

- `docs/README.md` of a project tells its people what they can ask for: one line for each skill, with a sentence
  to say and whether that document is in the project yet. Before, the file said how to read the documents and how
  to answer on the page, and nothing about what the plugin can do. The part is written again when a document is
  added; what people wrote outside it stays. A README from an earlier version gets the part when nobody changed
  the file, and with the user's word otherwise (`devdocs.py readme --add`). At set-up the agent also says which
  documents the project is likely to need and which not.
- The system, integration and acceptance test specifications find a requirement that lies in a group, a subfolder
  of its area. They looked directly under the area only, so a case that verified such a requirement was refused as
  "not in this project" and the page could not be rendered again; the acceptance overview left those requirements
  out. Every other document already looked in groups.

## 0.10.2

- A rule that is proposed and not answered stands in the decision register. In the coding rules and the working
  rules a proposal lived only in the rules document, so it was not among the things that wait for a decision and
  could not be answered there, while proposals of every design document were. Now a proposed rule names a proposal
  of the register (`decisions`), one item for the rules of one topic. The render says when a proposal is in no item,
  and when an item is answered and the rule still waits. The examples of both skills showed a proposal and an open
  point without an item; they name one now.

## 0.10.1

- An upgrade does not ask again about what the user already decided. A remark of a check that was left as it is
  ("keep it like this") is recorded when the upgrade is applied, and the next upgrade lists a document only for a
  remark that is new. Before, every remark came back at every upgrade and the same question was put again. A project
  brought up to date before this keeps, for each document, the answer that was given at its last upgrade. A note that only says what can now be
  written (0.9.0, 0.10.0) no longer leads to a question about rewriting what exists.

- The flowchart of an operation is no longer cut off at the right. The picture was as wide as its first columns only,
  so a branch inside a loop inside a branch ran out of it. Every shape now counts toward the width, the frame of a
  loop goes round the branches inside it, and a chart wider than the page scrolls sideways at full size.
- Each shape of the flowchart of an operation carries the number its step has in the list of steps below (`3`,
  `5.2`), so the chart says a step in a few words and the list says it in full. A box holds two lines; before, a long
  sentence took three and ran over the edge of the box. The check says so for any step whose words do not fit, and
  the skill says what `flow` is for. A text without spaces (Japanese, Chinese) is broken where the line is full.
- The expression of a step is broken into lines where a reader would break it: one statement on each line where
  several are separated by `;`, and a condition too long for one line before each `and` or `or` that joins its
  parts. Before, five statements and a five-part condition each stood on one line.
- A type is something a builder can write down. The module design said nothing on how to write a type, so a phrase
  ("table of kinds (width x height)") could stand where a type belongs. The skill now says what a type is, the check
  says so when a type reads as a description, and the example writes `list<CartLine>` where it had "list of CartLine".
- Labels of an architecture diagram have room between boxes that stand side by side. The space was fixed, so a long
  label lay on the boxes at both ends. It is now as wide as the widest label between the two. A line that goes round
  a group puts its label where it covers no box and no title of a group, and stays inside the frame both ends are in.
  A long name breaks after a hyphen, not in the middle of a word.
- The same for the other pictures with labelled lines. Business process: the space after a column is as wide as the
  widest label that starts in it, and a long label takes two lines; before, a label longer than the space lay under
  the next box. Screens: a label is no longer cut at 28 characters and a name at 22; both take two lines, the space
  beside a screen is as wide as its labels, a label stands at the end of its line that it shares with the fewest
  others, two labels in one place move apart, and a way past a screen in between goes round it. The data model, the
  flow of an API and the schedule were drawn with long texts and needed no change.

## 0.10.0

- New skill `write-module-design-html`: the design of the inside of a program. Each module is one design document
  a builder reads from the top: overview with what it deals with (callers, called modules, external interfaces, data
  used), its operations, its variables, each operation in detail, reference (data structures, state transitions,
  constants, calculations, external interfaces) and what is common to all operations. An operation has a table of
  its inputs, outputs and names with the logical and the physical name side by side, a flowchart drawn from its
  steps, the steps as a sentence with its condition and expression, and its errors. The renderer checks what joins
  the pieces: calls between modules, what is handed over, that every error of a called operation and every outcome
  of an external interface is dealt with, and an API and a module that must name each other. `--brief` prints the
  design in short. The lookup, the index, `stale`, `impact` and `seen` know modules.
- System architecture, API design and unit test specifications point to the module design where it takes over.

## 0.9.1

- The recording of a discussion no longer stops twelve hours after it was opened. The twelve hours run from the last
  message, so a discussion that goes on is recorded to its end. When a turn is not recorded (nothing said for twelve
  hours, or another session), the agent is told at that turn or at the start of the session, and tells the user.
- A priority is written when the people who decide say one, in any conversation, and is not asked for. An agreed
  requirement may have none; the renderer no longer refuses that. What must come first is recorded as a dependency,
  not as a priority.
- What the user tells you they want is decided. A wish of the person who decides ("I'd like it this way", "this
  would be better") is recorded as a decision and as an agreed requirement, without asking them to confirm their own
  words; the agent says in a line what it recorded. A discussion section is confirmed when the user says so or goes
  on after seeing it. Only what the agent proposed itself, what the user left open, and what another party decides
  still wait. Every session is told this.

## 0.9.0

- The design skills no longer assume one kind of software.
  - Screen design: a `stage` block places things on a surface of a fixed shape (nine positions and `fill`) instead of
    stacking them, an `area` block names what no block draws, a screen can have its own `width`, and an action
    started by something other than a button says so in `trigger`.
  - Common UI design: a `bare` frame, with nothing but the screen.
  - API design: an API need not be HTTP. `transport` and `call` name how it is called, and an outcome is the name or
    number that transport uses. The OpenAPI file holds the HTTP APIs.
  - System architecture: component kinds `client` and `library`, and the node `distribution`.
  - Requirements: the non-functional checklist asks about performance, compatibility and environment in terms that
    hold for any product.
  - Every session is told that a project designs what it has, and that an absent design document is not a gap.
  - `tools/any_kind.py` checks all of this.
  Existing documents are not changed by any of it.

## 0.8.3

- Lookups in place of reading every file. `devdocs.py requirements` prints the areas, actors, glossary and every
  requirement in a line, and the requirements of named areas or ids in full without their history. The database
  design and the business processes print what they hold with `render_spec.py <folder> --brief`, and named parts in
  full. The two skills use these where they said "read all of it"; every file is still read for work about the whole
  design. `tools/lookup_complete.py` checks that a lookup leaves nothing out.
- The example page of the database design is rendered again; it was left as it was in 0.8.2.

## 0.8.2

- Upgrade: an item of the decision register that the user had answered and that was asked again is settled from
  the answer already recorded, not left waiting for a second answer.
- Database design: what waits in the decision register is shown under its id, as the screen design and the system
  architecture show it. Questions (by who must answer) and proposals are two lists; a question is no longer listed
  under "proposed by the designer" with a note that told the reader to accept or delete it.
- Working files are removed when their work is in the documents. The sheet and the findings of a survey package are
  removed as soon as they are collected. Closing a job with every step done removes its working files.
  `devdocs.py tidy` says what lies under `.ai/tmp/`, whether it may go and why, and removes what is finished; it
  never removes an answer that was not applied or a list with open work. The session start tells of working files
  that can go or were not touched for two days, and tells every session to remove a working file the moment its
  result is in a document.
- An answer given to an item of the decision register is applied, not asked again. A condition ("B if it really
  happens, otherwise A") is decided by the agent after it has found the fact; a question back is answered by the agent.
  An item goes back to the user only when the answer contradicts a settled decision or depends on a fact that cannot
  be found, and then on the page, not in a chat thread.
- A question says what its answer depends on, with the facts looked up, and uses the user's word for a thing.

## 0.8.1

- Plans of jobs, after a review of what could go wrong with them. A name in any language names a job (a Korean name
  made a file without a name). Steps marked at the same moment by several workers are all kept (most were lost).
  `.gitignore` is changed only when a job is started, and the agent is told to say so; a renderer never changes it.
  The session start tells apart a job that stopped, one that may be running in another session, one that is finished
  and was not closed, and one nobody touched for two weeks, and asks the user before going on with any of them.

## 0.8.0

- A job survives a session that stops without warning. A job of more than three steps is written down before it
  starts (`devdocs.py work start`), each step is marked when its result is on disk, and what the user says in between
  is noted. The plan is kept in `.ai/plans/`, with a page the user can read, and is never committed. Every renderer
  notes there what it wrote, without anyone asking. The next session is told at its start what was left unfinished,
  what was written meanwhile and where to go on. It works the same for every skill: the session start tells every
  session to work this way.

## 0.7.6

- On the navigation page, the pages of a document (a single screen, for one) stand under their own document. Before,
  they were listed after the last document of the group, so screens showed under the common UI design.

## 0.7.5

- The situation of an item of the decision register is written and shown as short statements, one fact each, in
  place of one paragraph. `context` takes a list, a text with line breaks is shown line by line, and the renderer
  reports a statement that is too long.

## 0.7.4

- Every renderer writes the index of all documents again after it has written a document, so that a new document
  shows in `docs/INDEX.md` and on the navigation page at once. Before, a document made during a session was listed
  only when the next session started.
- In the diagram of the database design, the space between two columns of entities is as wide as the longest label
  of a relationship that crosses it. Before, a long label was cut off by the boxes.

## 0.7.3

- The rules of an item are written as rules: what the item accepts, one short fact per line, without file names or an
  account of which layer checks what. What the code does that looks wrong or undecided goes to the decision register
  as a question; it is not written into the rule.

## 0.7.2

- For a screen that is already built, the rules of every item a user types into are read from the code (the checks
  of the form, what the server accepts, the column) and written down, also when the code sets no limit. The renderer
  reports a typed item of a built screen that states no rule.

## 0.7.1

- The navigation page no longer lists files of a source folder (`kit.html` showed as an empty document).
- The number of an icon button in a mock-up stands at the corner of the button, not over the icon.
- An action that hands over to another window or service, changes several items or can end in more than one way
  gets its steps written; the skill says when.
- A decision of the user is recorded in the decision register or the requirements in the same turn; the discussion
  record alone is not where it lives. The session start says so to every session.

## 0.7.0

- How a component is drawn belongs to the project. Every component and frame of a mock-up is drawn from a part, a
  small template; the skills give a default for each, and a project gives its own in `docs/design/ui/source/kit.html`
  for the parts its product draws differently. The samples of the UI guide are drawn with the same parts.
  `render_spec.py --kit` prints the default parts. A part of the project is checked: it uses only the values it is
  given, keeps the ones a screen needs, and loads and runs nothing.
- A select is drawn by the style sheet: it shows a greyed placeholder when it has no value, a state can show it with
  its list open, and its arrow can be an icon of the project. A badge takes any tone. A screen shown as a dialog takes
  a note and a close mark. A frame takes a line under the user's name and a button at the end of the open screens.
- Every icon is also a CSS variable (`--ui-icon-<name>`) for the project's own rules.

## 0.6.3

- On the decisions page, an item answered there shows "answered, not applied yet" wherever it is listed (the waiting
  list, the list of all items, its own card), with a count of how many were answered. Before, it looked the same as
  an item nobody had answered until the agent applied the answer.

## 0.6.2

- A proposal of the agent is named as the agent's. The session start tells every session that "the user asked for"
  needs a record of the user's words, and that a proposal nobody asked for is taken back, not put to the user as a
  choice. The common UI design does not propose a colour or typeface for a product that is already built unless the
  user asks for a change.

## 0.6.1

- The product's own icons work for any icon library that can be read as shapes: `icons.json` takes `style` (`stroke`
  or `fill`) and `view_box`. The examples in the skill no longer name one product or one library.

## 0.6.0

- Mock-ups of a built product can look like the product. The common UI design takes the height of inputs and buttons
  (`shape.control_height`), a `look` for card (`ruled`), badge (`solid`) and table (`boxed`), and `source/extra.css`
  for rules of the product that tokens and looks cannot say. `page_tabs` may list the screens shown as open.
- The product's own icons: `source/icons.json` holds the drawings of the icon library the product already uses, and
  the mock-ups show those. Looks for select (`unfold`) and modal (`centered`); `logo` on a frame.
- Screen blocks draw what list screens of business products have: a line under the title (`note`), a search panel that
  folds (`fold`), a row with the number of rows and small controls (`toolbar` with `text`, `plain`, `labels`), a tree
  (`levels`), columns that can be sorted (`sort`), a form with fields over the whole row (`wide`), and a dialog with a
  line under its title and a close mark (`note`, `close`). A dialog now covers the whole page.
- A built screen lists its parts (`built.parts`): everything it shows, read from the code, each with where the design
  has it. The renderer refuses a design that lacks a part or shows an item or action the built screen does not have
  and the design does not name as added. What cannot be drawn is listed in the document and reported.
- A built screen is drawn as a mock-up; a capture of the running product is not put in its place.
- For a built product the first built screen is drawn as the reference and shown to the user beside the real page
  before the other screens are made.

## 0.5.0

- Waiting items of the decision register can be answered on the page. `answer_server.py start` (track-decisions) serves
  the documents on the user's own computer; the decisions page opened through it shows the options to pick from and a
  field for a remark with every waiting item. Answers are kept in `.ai/tmp/answers/`, and the agent applies them to the
  register and the documents (`answer_server.py list`, `clear`). The session start says when answers wait.
- The decisions page offers "none of these" for an answer of the user's own.
- Wording: `docs/INDEX.md` is called the index of the documents everywhere, no longer the map. The skills that ask the
  user (requirements, database, API, operation scenarios, discussions) all ask one question at a time.
- Screens and the common UI design of a product that is already built are read from its code. A built screen is read
  before its design is written (search conditions, columns, values, actions, texts), recorded with the new field
  `built` (the files, the date, and where the design departs on purpose), and compared with the mock-up before it is
  reported as done. Values of closed lists in a mock-up are never made up. The common UI design takes the values the
  product has, names the file each was read from, and proposes only what is not there.
- The common UI design accepts the width of the side menu and the height of the header (`shape.nav_width`,
  `shape.header_height`) and a source per value of type and shape (`from`); the guide shows every value with its source.
- Mock-ups can take the shape of an existing product. A frame of the common UI design may have the menu run from the
  top of the page with the brand above it (`layout`), mark the current menu entry with the primary colour
  (`current`), group menu entries, carry icons in the menu and the header, and show open screens as tabs. Actions
  may carry an icon (shown alone in the row of a table), an input may have a choice joined to its front (`lead`), and
  the actions of a table may stand in its first column. The style sheet carries a set of plain line icons.
- `docs/README.md` is written once for the people of the project: how to read the documents and how to answer the
  decision register on the page. A file that is already there is not touched.
- Small clean-up found by a lint pass: unused variables and imports.

## 0.4.2

- The session start writes the map and `docs/index.html` in a project that is set up and has none yet. Before, the hook
  only spoke where `docs/INDEX.md` already existed, so a project in which nobody had run `devdocs.py index` got neither
  the map, nor the name to record under, nor the notice that the skills were updated.
- Architecture diagrams: a line between two boxes of a column that have other boxes between them goes round by the
  side instead of running through them with its label on top of one, and a column leaves room for the label of a line
  between neighbours.

## 0.4.1

- After the setup, `init.py inspect` no longer lists the documents the skills made as files the project had before.
- Questions carry their context beside them and offer answers that differ in substance; a draft of business requirements
  is shown whole, for reading, and not put to a vote of "agree or change".
- The instructions no longer speak of functions "hung on" a requirement, and the map tells the agent not to carry English
  turns of phrase into the user's language word for word.
- `upgrade-dev-docs` renders a document right after changing it, and `upgrade.py done` refuses while a source is newer
  than its page.
- Questions are asked one at a time, with the tool's question dialog where it has one; what is to be read goes into the
  rendered document, not into one long chat message together with the questions.
- Work already settled in an upgrade stays settled when a still newer version is installed in the middle of it.
- An upgrade note can be marked `(replaced in X.Y.Z)`: a project that jumps past that version is not asked for it.

## 0.4.0

- New skill `upgrade-dev-docs`: after the plugin was updated, turns what the versions in between ask of a project that
  already has documents into a list of work, has each piece done with the user, then renders every document again and
  records the version with what was done and skipped. The session start says when the documents are behind.
- `extract-requirements` settles the business requirements of an area first, from documents and the user, and records
  for each function read from code which of them it serves.
- A question in the decision register carries its `context`, and `options` when the answer is a choice; the renderer
  warns about waiting questions without context. Questions are put as a choice between named answers, not as yes or no.
- `docs/index.html`: one page to move between the rendered documents, with two of them side by side when wanted.
  `devdocs.py index` and the session start write it.
- Archiving a file that version control ignores moves it to `docs/local/archive/`, which is ignored too. Before, it went
  to `docs/archive/` and showed up as a new file to commit.
- `init.py inspect` writes nothing. The findings are recorded with the first `decide`.
- The scripts leave no cache files in the plugin's folder.
- The inspection also finds the other folders in the agent's folder, such as `.claude/hooks/` and `.claude/scripts/`.
- `init.py split F-04` lets the user decide about the files of a finding one by one, for example keep three rules and
  archive the rest.
- A decided finding whose files are gone (removed by hand, or in another repository) stays on record with its note, and
  the map of the documents lists such notes, for example where a removed document can still be read.
- The survey counts dependency lock files and generated code and leaves them out of the reading
  (`survey --with-generated` takes everything), and the agent says what a survey costs before it hands the reading out.
- Workers of a survey or an extraction are started four at a time, not all at once.
- `extract-requirements` writes the requirements as soon as the user has gone through the candidates, as unreviewed,
  and updates them with each answer, instead of holding the document back until every question is settled.
- The requirements page shows the date and the person once for several history entries of one day.
- `extract-requirements` sizes its questions to what can be answered in one go: a question that needs thought is
  asked alone, short ones go together, and what does not block writing is registered as a waiting question.
- Entries are recorded under the name of the person working, never under the name of an AI tool. The map says so,
  the session start hands the name over, and `devdocs.py who --fix` mends entries that name a tool.
- `init.py note F-11 "text"` adds a note to a decided finding without deciding it again.
- After moving or removing, `apply` names the documents left in the project that still point at a file that is gone.
- Files that a hook of the project still calls are not moved or removed until the user has taken the hook out of the
  settings.
- `init-dev-docs` asks first which way of working leads when the project's instruction files prescribe one, and is
  described so that a request to tidy up or replace a project's existing files reaches it.

## 0.3.0

- `init-dev-docs` inspects an existing project before it sets it up: its agent instruction files, its own skills,
  rules, agent definitions, hooks, other plugins, templates, documents and the repositories inside it. The user
  decides about each finding: archive, remove (only on the user's own request), take over, keep, or turn off.
  `init.py inspect`, `decide`, `apply`.
- The decisions reach every later session through the map of the documents: what is kept and which skills are
  therefore not used, what a skill takes over, what the user still has to turn off.
- Before, only files in the skills' own folders were noticed (`setup --archive` still works for that case).

## 0.2.2

- The browser that takes the pictures of screen mock-ups and prints a meeting brief keeps its sandbox. It is given
  up only where the browser cannot start with one.
- `define-ui-design`, `write-screen-design-html`: a value of the design tokens could close the style element of
  the page it was written into. It no longer can.
- `SECURITY.md`, and a test (`tools/escape_test.py`, run on every pull request) that text in a source cannot
  become markup in the HTML of any document skill.

## 0.2.1

- `init-dev-docs`: a project that already has files in the folders the skills write into is no longer set up over
  them. The setup stops and lists the files; with the user's agreement (`setup --archive`) it moves them, unchanged,
  to `docs/archive/`, where the survey lists them. Before, such files were left out of the survey and could be
  overwritten by a render.
- Every document skill refuses to write into a project that was not set up (`docs/devdocs.json` missing) and
  points to `init-dev-docs`. Checking (`--check`) and the examples are not affected.
- Skill descriptions that strict YAML readers rejected (five skills) are fixed, and descriptions are English only.
- README: the skills by situation (when, what you say), what the skills add to a project, and what happens to
  documents it already has.

## 0.2.0

- New skills: `define-working-rules`, `define-coding-rules`, `write-code-definitions-html`,
  `write-system-test-spec-html`, `write-acceptance-test-spec-html`.
- Database, screen and API designs point to code sets of the code definitions.
- Subversion is supported next to Git for keeping private folders out of version control.
- `find-dev-docs` lists confirmed designs that point to a code set whose values changed.
- `track-decisions` checks that every requirement named in `reflected_in` exists and names the decision.
- The survey of `init-dev-docs` takes the other repositories of a project along.
- The map of the documents tells the agent what implementing involves: read the requirements and designs first,
  follow the rules, and finish with `finish-implementation` without being asked. A point that needs someone
  else's answer is named to the user, and registered as a decision item only after the user agrees.
- Labels of every document in 13 languages. Ten of them are machine translated.
- README rewritten around the map of the documents.

## 0.1.0

- First set of skills: requirements, decisions, business process, architecture, database, UI and screen,
  API, environment, operation scenarios, project plan, unit and integration test specifications, meeting
  brief, finishing an implementation, finding documents.
