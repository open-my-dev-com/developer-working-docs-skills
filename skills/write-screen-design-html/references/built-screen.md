# When the screen is already built

Read this before you define any screen of a product whose code exists, in full or in part. A built screen is read from its code, not designed again.

## Contents

- When the screen is already built

## When the screen is already built

A screen that exists in the code is **read, not designed again**. The design of a built
screen records what the screen has; the mock-up shows that screen, not a screen of the same
name that you imagine. Ask at the start whether the product is built, in full or in part,
and for each screen on the list say whether it is built.

For a built screen, before writing its file:

1. **Find its code**: the file the screen is built in (a page, a view, a window, a scene),
   the components it is built from, the calls it makes, the lists of values it offers. Read these files yourself. A summary from a worker
   ("the list pages share a search panel") gives the rules, not this screen's items; check
   each screen against its own files.
2. **Take from the code, one by one**: everything the screen shows, in the order it shows
   it; everything a user can change, with its way of working (for a search condition, how
   it matches; for a table, every column in order); every action, whatever starts it (a
   button, an icon in a row, a key, a gesture); the title and the text under it; every closed list of values with the values as
   they are in the code or in the code definitions; the messages; what is hidden or
   disabled under which condition.
   **For every item a user types into or sets, read its rules from the code, in every
   place that holds one. A product with a server and a database has three; another product
   has the same question in its own places (the screen, whatever receives the value,
   wherever it is kept):**

   | Place | What it holds |
   |---|---|
   | The checks of the screen itself (the validation of the form, the handlers of the screen) | Required, length, the characters allowed, a pattern, a range, what depends on another item |
   | What receives the value (a server's request type and its validation, or the function or program it is handed to) | The same, as that side enforces it; often stricter or simply different |
   | Where the value is kept (a column, a file, a setting) | The type and the length that can be kept at all |

   **Write the rule, not the report of how you found it.** `rules` says what the item
   accepts, in the words of someone who uses or tests the screen: one fact per line, short.

   | Write | Do not write |
   |---|---|
   | Required. | The form checks for one character or more and the server only for a non-empty text, so one space passes (`order.schema.ts`, `create-order.dto.ts`). |
   | Length: no limit. | Neither the form, the server nor the database limits the length; the column is TEXT (`schema.prisma`). |
   | Characters: no limit. Upper and lower case are different values. | The value is stored as typed, without trimming or changing case, so `ab-1` and `AB-1` are two codes (`orders.service.ts`). |
   | Must not be the same as one that exists, including a deleted one. | A deleted one passes the duplicate check of the server (`findByCode`) but is stopped by the unique index. |

   - No file names, function names, table or column types in a rule. Where the screen was
     read from is said once, in `built.files`.
   - No account of which layer checks what. The reader needs the rule that holds for the
     user. When the layers disagree, the rule that holds in the end is the rule.
   - "No limit" is a rule and is written ("Length: no limit."), so that an empty `rules`
     never has to be read as "anything goes". The renderer reports a typed item of a built
     screen that states no rule.
   - **What looks wrong or undecided is a question, not a rule.** A space passing as a
     value, two codes that differ only in case, a code of a deleted record that cannot be
     used again, a field that surely should have a limit and has none: each goes to the
     decision register as a question for the user (`track-decisions`), with what the code
     does now and the options. The item names the question in `decisions`. The rule in the
     screen design stays what the product does today until the user decides.

3. **List the parts first, then write the screen from the list.** A mock-up of a built
   screen may differ in small things (a spacing, a weight). It may not lack something the
   screen has, and it may not show something the screen does not have. The list is what
   makes that checkable:

   ```json
   "built": { "files": ["frontend/src/pages/orders/OrderListPage.tsx"], "read_on": "2026-12-14",
     "parts": [
       { "what": "Search condition: order number, with the way of matching", "at": "item:q_no" },
       { "what": "Row action: open the order (eye icon)", "at": "action:open" },
       { "what": "Line under the title saying what the screen is for", "at": "layout" },
       { "what": "Tabs of the open screens", "at": "frame" },
       { "what": "The header row stays while the list scrolls", "at": "none", "why": "A mock-up does not scroll." } ],
     "added": ["q_region"],
     "differs": ["The design adds a filter by region (REQ-ORD-012); the built screen has none."] }
   ```

   - `parts`: **everything the built screen shows**, read from its code one by one, top to
     bottom: every search condition, every column, every button and icon, every text, every
     control above and below a list, every part of a dialog. One entry each. `at` says
     where the design has it: `item:<key>`, `action:<key>`, `message:<key>`, `layout` for
     something a block draws (a note under the title, the number of rows), `frame` for
     something of the frame, or `none` with `why` when the skills cannot draw it.
   - `added`: keys of items and actions the design adds to the built screen, each explained
     in `differs` with the requirement or decision that asks for it.
   - `files` are paths from the project root.
   - The renderer checks both ways. A part that names an item or action the screen does not
     define is refused. An item or action in the layout that no part names and `added` does
     not list is refused: either the built screen has it and the part is missing, or it was
     made up and comes out. A part with `at: none` is shown in the document and reported, so
     that the user knows what the mock-up lacks.
   - Do not shorten the list to make it pass. Count the parts against the code before
     rendering: the columns of the table in the code and in `parts` are the same number.
4. **Use what the product has.** A search panel with a title that folds is a `card` with
   `fold`; the row above a list with the number of rows and the small controls is a
   `toolbar` with `text`, `plain` and `labels: false`; a tree is a `table` with `levels`;
   a dialog with a line under its title and a close mark is a `modal` with `note` and
   `close`. Draw what is there. Do not flatten it to the simplest block.
5. **Compare after rendering.** Put the mock-up next to the built screen (the running page
   when the user can show it or a browser is available in this session, otherwise the code
   again) and go through search conditions, columns, values, actions and texts. Tell the
   user every difference found. A difference is either corrected in the design or, when the
   user wants the change, written into `differs`. Do not report the screen as done before
   this comparison.

**A built screen is drawn as a mock-up, like any other.** Do not offer a capture of the
running screen as its design picture, and do not ask the user to choose between captures
and mock-ups. A capture cannot be changed when a requirement changes, shows one state
with whatever data happened to be there, and needs the product running and a login; the
design has to be something the next change is made on. Attaching pictures (`design`) is
for screens the customer designs in their own tool. A running page may be looked at to
compare, when the user offers it; the design does not depend on it.

**What cannot be drawn is drawn by a part, not left out.** When the product shows something
no block or item draws (a handle on a column header, a user box with a picture), do not
write it off with `at: none` at once. The common UI design can draw any component its own
way through its kit (`define-ui-design`, "The kit"): write the part there, render the UI
design, and draw the screen again. `at: none` is for what a still picture cannot show
(scrolling, a hover).

**The first built screen is the reference.** Before the other screens, take one built
screen that has the usual parts (a list with search, and its dialog for a new entry), draw
it, and show the user the mock-up beside the real page. Go on only when the user says the
two look alike. What still differs is settled in the common UI design first (the frame,
the tokens, the `look` of components, `extra.css`), then rendered again; it is not patched
on one screen. When something cannot be drawn with what the skills offer, say so plainly
with the list of what differs, and do not call the mock-up the same.

What the code does not settle (why a column is there, who may use a button) is asked, as
for any screen. A built item that no requirement asks for is not dropped and not given an
invented reason: it is recorded as built and raised with the user, the same way
`extract-requirements` treats a function whose purpose is not known.

The values in a mock-up of a built screen are the product's own where they are not about
people: the names of the types, states and codes come from the code. Made-up values are
for personal data only (names, phone numbers, addresses).

Opening a running page that needs a login is the user's decision: ask, use only an account
they name, and never write the password anywhere. Screenshots of a running page go under
`docs/local/`.
