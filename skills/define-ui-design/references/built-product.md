# When the product is already built

Read this before you propose anything for a product that already runs: its design is in the code.

## When the product is already built

A product that runs already has its design: it is in the code. **Read it before proposing
anything, and propose only what the code leaves open.** The guide of a built product is a
record of what is there, not a new look. Changing a value that exists (a different corner
radius, a narrower menu) is a proposal for the user, shown beside the value it would
replace, never a silent replacement.

Read the code yourself, or have it read and check the answer against the files: a summary
such as "the components follow these rules" does not carry the values.

| What | Where it usually is |
|---|---|
| Colours, typeface, body size, corner radius, spacing step | The theme or token file, the CSS variables of the root, the configuration of the styling library |
| Width of the side menu, height of the header, what the header and the menu hold | The layout component every page is placed in |
| Which components are in use and how (search panel, table with fixed columns, dialog, how an error is shown) | The shared components and two or three pages that use them |
| Menu entries, in their order and grouping | The menu or route definition |

Then:

1. Write each value into `tokens.json` with `from` naming the file it was read from
   (`"from": { "radius": "frontend/src/styles/theme.css" }`). A value you could not find
   stays without `from` and is shown as proposed; tell the user which ones those are.
2. Give `shape.nav_width` and `shape.header_height` when the product has a side menu and a
   header, so that mock-ups have the proportions of the real pages.
3. Name the product in `basis` of `project.json`, with the folder that was read.
4. Set `shape.control_height`, the `look` of card, badge, table, select and modal, the
   product's own icons (`source/icons.json`, see `frames.md`) and, for what remains,
   `source/extra.css` (see `components.md`).
5. Compare. Open one built page and the frame of the guide side by side: the running page
   when the user can show it or a browser is available in this session, otherwise the code
   of the layout. List what differs and tell the user. Shape the frame like the product
   first (`layout`, `current`, groups and icons of the menu, `header`, `page_tabs`; see
   "Frames"); what the style sheet still cannot draw is said in the `use` of the frame, in
   words, and told to the user.

Opening a running page that needs a login is the user's decision: ask, use only an account
they name, and never write the password anywhere. Screenshots of a running page go under
`docs/local/`, not into the shared documents.

When values are read from a design tool, read them; do not estimate a colour from a
picture. If a connection to the tool is available in this session use it, otherwise ask the
user for an export of the styles or for the values.

When the user asks for the colours, components or screens to be **made** in the design
tool, that is the skill `draw-screens-in-design-tool`, after this design is settled.

**The brand is the customer's.** The primary colour and the typeface are theirs to give.
When they have none and the product is not built yet, propose, and say that it is a
proposal; register it as a proposal (`track-decisions`) when the customer has to choose.

**A built product already has its colour and typeface: those are the values.** Do not
propose another colour or typeface for it unless the user asks for a change. "The product
uses the default of its component library" or "no typeface is set for Korean" is something
to tell the user in a sentence; it is not a reason to put your own choice into the tokens.

**A decision in `basis` names the decision.** When a line of `basis` rests on something the
user decided (how screens are designed, that phone screens are made apart from the PC
ones), its `ref` is the item of the decision register or the requirement that holds it.
If neither holds it yet, record it there first.

**Say whose proposal it is.** What you propose is your proposal. Say it in the sentence of
the `basis` entry ("proposed by the AI assistant, not asked for"); the fields that name a
person (`by`, `confirmed_by`) still hold the person you work for, never an AI tool. Never
write "at the user's request" unless the user asked for it and the requirement or the item
of the decision register that holds it is named in `ref`. When you find a proposed value
in the tokens that no such entry shows the user asked for, and the product has
a value of its own, put the product's value back, tell the user in one sentence what you
took out, and go on. Do not ask the user to choose between the product's value and a
proposal they never asked for.
