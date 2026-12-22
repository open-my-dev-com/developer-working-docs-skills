---
name: define-ui-design
description: Defines the common UI design of a project once, under docs/design/ui/, so that every screen mock-up made afterwards looks like one product, on whatever it runs. It covers colours, type, spacing, the components in use with the rule for when each is used, and the page frames screens are placed in. Starts from what the customer already has (a brand guide, a Figma file, an existing product, whose values are read from its code and named with their source) and proposes only what that leaves open, for the customer to confirm. Renders a style sheet (ui.css) that the mock-ups are drawn with, and a guide (HTML and Markdown) showing every colour with its text contrast, every component in its states and every frame. Use before screen mock-ups are made, when the user asks for a design system, a style guide, UI tokens or a look for the product, or when mock-ups made so far do not look alike. Not for designing individual screens, and not needed when the customer delivers finished screens from their own design tool.
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install.
---

# Common UI design

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop. Do not write the result by hand instead.

Mock-ups of screens are shown to the customer and pasted into design documents. Made one
by one, they drift: a button is blue on one screen and green on the next, a form has its
labels above on Monday and beside on Tuesday. This skill settles the look once. Everything
after it is assembled from the same parts.

The source is under `docs/design/ui/source/`. Generated from it:

- `ui.css`: the style sheet every mock-up of the project uses,
- `ui.html` and `ui.md`: the guide, to show the customer and to confirm.

## First: where does the design live

Ask, before proposing anything:

| The customer | What this skill does |
|---|---|
| Designs every screen in their own tool (Figma or another) and hands them over | Little. Record the tool and where the files are in `basis` of `project.json` and do not render: with no tokens, components and frames there is no guide to make. Screens are taken from there; mock-ups are not made. Stop unless mock-ups are wanted as well |
| Has a brand guide, a design system or an existing product, but wants mock-ups from the project | Take colours, typeface and component style from it, name the source on each value, and propose only what it leaves open |
| Has nothing | Propose the whole, plainly as a proposal, and have the customer confirm it |

### When the product is already built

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
   product's own icons (`source/icons.json`, see "Frames") and, for what remains,
   `source/extra.css` (see "Components").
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

## Settle it in conversation

The design is worked out by talking with the user, the same way the other documents are.
You do not hand over a finished look to accept or reject.

- **Read first.** What the customer gave (the guide, the design file, the existing product)
  and what the requirements and processes say the product is: who uses it, on what device,
  for how long at a time. An admin site used all day and a shop opened on a phone want
  different things.
- **Ask a few things at a time**, the most deciding first: who uses it and on which
  devices; whether there is a brand to follow; what it should feel like, in their words or
  by products they point to; anything it must not look like. Let each answer decide the
  next question.
- **Show, then ask.** Colours and spacing are hard to judge in words. After the first
  answers render a draft and let the user react to the guide; ask about what they see.
- **Recommend, with the reason and what it costs**, and let the user decide. "A side menu
  suits the admin site because staff move between orders and members all day; it takes a
  fifth of the width." Nothing goes in because products usually have it.
- **Whose answer is it?** The user may speak for the customer, pass on what the customer
  said, or give their own taste. Ask when it matters: a colour the customer chose and a
  colour the developer likes are not the same thing in the guide. Record the customer's
  values with `from`; the rest stays proposed.
- Use `discuss-requirements` for the conversation when it is available, so that what was
  said is on record and can be cited.

### When the requirements turn out to be thin

Working out the look often shows that the requirements do not say something the design
depends on: whether members use it on a phone, whether staff with different roles see
different menus, which languages it must be shown in, whether it has to be usable with a
keyboard or a screen reader. **Do not decide such a thing as a matter of design.** It is a
requirement that is missing.

Stop on that point, say what is missing and why the design needs it, and have it settled
as a requirement: a requirements conversation with `discuss-requirements`, reflected with
`write-requirements-spec-html`. Then come back and name the requirement where the design
rests on it, in `basis` (`{ "what": "Members order from a phone", "ref": "REQ-COM-004" }`)
or in the `use` of the frame or component concerned. If the answer has to wait, register
the question and list its id under `decisions` at that place; the design goes on around
it. This skill never edits `docs/requirements/`.

A requirement added or changed this way may be named in other documents; `devdocs.py impact
<REQ id>` of `find-dev-docs` lists the places, and each is carried through by the skill that
owns it.

### When the answer is not known yet

Often the user cannot decide on the spot: the brand colour has to come from the customer's
marketing team, the customer has to choose between two proposals. **Never guess and never
drop the question.** Register it with `track-decisions` (a question, or a proposal with its
options; `raised.doc` is `ui`) and list its id under `decisions` at the place it belongs to:

```json
"primary": { "value": "#1f5fbf", "decisions": ["DEC-031"] }
```

`decisions` may sit on a token, a component, a frame, or in `project.json` for something
about the design as a whole. Put in the value you are working with meanwhile, so that the
guide can be drawn; it stays marked as proposed. The guide lists what waits and on whom,
and **the design cannot be confirmed while an item it lists is waiting.** Carry this state
through the whole conversation: at the end, tell the user what is waiting and on whom.

## Tokens

`tokens.json` holds the few values everything else is derived from.

```json
{
  "color": {
    "primary": { "value": "#1f5fbf", "from": "Customer brand guide 2026, p. 4" },
    "on_primary": "#ffffff",
    "background": "#f5f7fa", "surface": "#ffffff",
    "text": { "value": "#1c2530", "from": "Customer brand guide 2026, p. 4" },
    "text_muted": "#5b6876", "border": "#d3dae2",
    "danger": "#c0362c", "success": "#1f7a4d", "warning": "#b26a00", "info": "#1f5fbf"
  },
  "font": { "family": "\"Noto Sans KR\", system-ui, sans-serif", "size": 15 },
  "shape": { "radius": 6, "space": 4, "nav_width": 260, "header_height": 56,
             "from": { "radius": "frontend/src/styles/theme.css", "nav_width": "frontend/src/layout/Sidebar.tsx" } }
}
```

- A colour is `#rrggbb`, or an object with `value` and `from` (where it was taken from). A
  value with no `from` is shown in the guide as proposed.
- The eleven colours above are required; further named colours may be added.
- `font.size` is the body size in px; headings and small text are derived from it.
  `font.family` names fonts, it does not ship them. A font that is not installed where the
  mock-up is opened falls back to the next in the list, so end the list with system fonts,
  and do not embed font files: they are licensed.
- `shape.space` is the step every gap and padding is a multiple of; `shape.radius` the
  corner radius.
- `shape.nav_width`, `shape.header_height` and `shape.control_height` are the width of the
  side menu, the height of the header and the height of inputs and buttons in px. Leave
  them out and they are derived from `font.size`; give them when the product is built or
  the customer's guide states them. A product with small, dense controls looks nothing like
  its mock-up until `control_height` is right.
- `from` in `font` and in `shape` is an object with a text per value (`family`, `size`;
  `radius`, `space`, `nav_width`, `header_height`, `control_height`): where that value was taken from. A plain
  text in `font.from` is about `font.family`. The guide shows every value with its source,
  and "proposed" where there is none.

The renderer computes the contrast of the text colours where the style sheet uses them
(body and muted text on the background and on the surface, text on the primary colour,
links and error text on both) and warns below
4.5:1, the least WCAG 2 asks of body text. Pass the warning on. Whether a brand colour that
falls short is kept is the customer's decision, not yours; do not quietly darken it.

## Components

`components.json` lists the components **this product uses**, each with the rule for when
it is used:

```json
[
  { "kind": "button", "use": "One primary button per screen, for the action the screen exists for. Delete is always the danger button." },
  { "kind": "table",  "use": "Lists in the admin site. Amounts are right-aligned." }
]
```

Kinds: `button`, `link`, `field`, `input`, `select`, `textarea`, `checkbox`, `radio`,
`table`, `card`, `tabs`, `alert`, `toast`, `badge`, `modal`, `pagination`, `breadcrumb`, `toolbar`,
`empty`.

How a message reaches the user is decided here, once, in the `use` of `field` (errors of
one item), `alert` (at the top of the content), `toast` and `modal`: which kind of message
goes which way. The screen designs then only say which way each message is shown.

A component may say how it looks in this product, where products differ, with `look`:

| Component | `look` | Is |
|---|---|---|
| `card` | `ruled` | The title stands in its own strip, with a line under it |
| `badge` | `solid` | Filled with the colour, light text (the default has a light background and a border) |
| `table` | `boxed` | A border around the table, a shaded header row, cells centred vertically |
| `select` | `unfold` | An up-and-down mark at the right instead of the down arrow. Another mark: `.ui-select{--ui-select-arrow:var(--ui-icon-<name>)}` in `extra.css`, with an icon of `icons.json` |
| `modal` | `centered` | The dialog stands in the middle of the page (the default is near the top) |

The look of `card` is the default for every card of the product; one card that differs
says so on its own block in the screen (`"rule": false`).

```json
{ "kind": "badge", "look": "solid", "use": "States of a record. Used and unused are told by the word, not by colour." }
```

**How a component is drawn belongs to the project.** Tokens and looks cover the common
cases. When the product draws a component in a way they cannot say, the project draws that
part itself (see "The kit"). Do not ask for a new option of the skill, and do not leave a
difference standing because no setting exists for it.

What tokens and looks cannot say about style goes into `source/extra.css`: rules of the product for
the `.ui` classes, added to the end of the style sheet (a lighter label, tighter table
cells, the shape of a page tab). Keep it short and take every value from the product's
code, with a comment naming the file. Every selector starts with a `.ui` class; nothing is
loaded (`@import` and `url(` are refused). An icon is used through its variable,
`var(--ui-icon-<name>)`, which every built-in icon and every icon of `icons.json` has. It is for making the mock-ups of a built product
look like the product. It is not a place to design.

Do not list a component because products usually have it. Start from what the requirements
and processes call for (a list to search needs `toolbar`, `table`, `pagination`, `empty`; a
form needs `field` and its inputs; something that cannot be undone needs `modal`) and add a
kind when a screen first needs it. The `use` rule is what keeps two people from solving the
same thing two ways; write it so that it decides a real case.

## Frames

`frames.json` lists the frames: what surrounds the content of a screen, if anything does.

```json
[
  { "key": "admin", "kind": "app", "name": "Admin site", "brand": "Shop admin",
    "use": "Every screen staff use.", "nav": ["Orders", "Members", "Products"] },
  { "key": "entry", "kind": "plain", "name": "Entry", "use": "Sign-up, login and other single-form screens." }
]
```

`kind` is `app` (header, side menu, content), `plain` (header and one centred block),
`bare` (nothing but the screen itself: a full-screen view, a display, a window without
the product's menus) or `mobile` (a phone-width column, with a tab bar when `nav` is
given). Every screen names
the frame it sits in, so define one per kind of place the product has, no more.

An `app` frame can be shaped like the product it is for:

```json
{ "key": "desktop", "kind": "app", "name": "Work screens (PC)", "use": "Every screen a signed-in user works on.",
  "layout": "side", "current": "solid", "brand": "Shop admin", "brand_note": "Order management",
  "page_tabs": true, "user": "Admin",
  "header": [ { "icon": "moon", "label": "Display mode" }, { "icon": "bell", "label": "Notices" }, "Korean" ],
  "nav": [ { "label": "Dashboard", "icon": "grid" },
           { "group": "Admin", "items": [ { "label": "Products", "icon": "box" }, { "label": "Users", "icon": "users" } ] } ] }
```

- `layout`: `top` (the header runs across the page and the menu is under it; the default) or
  `side` (the menu runs from the top of the page with the brand above it, and the header is
  beside it). `brand_note` is the line under the brand in the `side` layout.
- `current`: how the current menu entry is marked, `soft` (a light background of the
  primary colour; the default) or `solid` (the primary colour with its text colour).
- `nav`: an entry is a text, an object with `label` and `icon`, or a group (`group` with
  its `items`). A label is used once in a frame: screens name their current entry by it.
- `header`: what stands at the right of the header, in order: a text, an object with
  `label` and `icon` for an icon button, or the same with `"menu": true` for a labelled
  choice that opens (the language, the account).
- `page_tabs`: `true` when the product shows the open screens as tabs under the header, or
  a list of the screens shown as open besides the current one.
- `logo`: the letter or two shown in the logo box of the `side` layout (the first letter of
  the brand when left out).
- `user_note`: a line under the user's name (their role). `page_tabs_add`: `true` when the
  row of open screens ends with a button to open another.
- `user`: the name shown for the signed-in person, at the foot of the menu in the `side`
  layout and in the header otherwise.

**Icons** are named from a fixed set the style sheet carries: `bell`, `box`, `building`,
`calendar`, `chart`, `check`, `clock`, `close`, `columns`, `copy`, `down`, `download`,
`edit`, `eye`, `file`, `filter`, `globe`, `grid`, `help`, `home`, `image`, `info`, `left`, `list`,
`lock`, `menu`, `moon`, `more`, `pause`, `pin`, `play`, `plus`, `refresh`, `right`,
`search`, `settings`, `shield`, `sort`, `tag`, `trash`, `truck`, `up`, `upload`, `user`, `users`.
They are plain line drawings that say "an icon is here, for this".

**The product's own icons.** A built product draws its icons from a library it already
has. Put the ones the screens use into `source/icons.json`, so that mock-ups show the same
drawings:

```json
{ "from": "<package of the icon library> <version> (<licence>)", "style": "stroke", "stroke_width": 1.5, "view_box": 24,
  "icons": { "edit": [ ["path", { "d": "M15.2 5.9L16.6 4.5 ..." }], ["path", { "d": "M11 20H17" }] ],
             "user-circle": [ ["circle", { "cx": "12", "cy": "8.8", "r": "2.5" }], ["path", { "d": "M16.7 20.5 ..." }] ] } }
```

- Take the shapes from the files of the library that is installed in the product (its
  package under the dependency folder), never from memory and never from a library the
  product does not use. `from` names the package, its version and its licence; read the
  licence file, and when it does not allow copying the drawings, tell the user and keep
  the built-in icons.
- A name is lowercase letters, digits and hyphens. A name of the built-in set is replaced
  by the product's drawing; other names are added. Name an icon by what it is in the
  product (`invoice`, `user-account`), and use that name in frames and actions.
- A shape is `[tag, attributes]`: `path` (`d`), `circle`, `ellipse`, `rect`, `line`,
  `polyline`, `polygon`, each with its numbers and, when it has one, `transform`. Colours
  and stroke settings of the library are left out; `stroke_width` is given once.
- `style` is `stroke` for a library that draws lines (the default) or `fill` for one that
  draws filled shapes; `view_box` is the size of the square the library draws in (24 when
  left out). Read both from one icon file of the library; do not assume them. A product
  that mixes line and filled icons keeps the kind most of its screens use here and the
  built-in drawing for the rest, and says so to the user.
- A library that is a font, or that keeps its drawings where they cannot be read as
  shapes, cannot be taken over: keep the built-in icons and tell the user.
- Only the icons the documents use, not the library.
- Which library this is depends on the product. Find it in the product's dependency list
  and in the imports of its components; nothing about it is fixed by this skill.

For a product that is already built, take `layout`, `current`, the groups and order of the
menu, what the header holds and whether screens open as tabs from the layout component of
the code, the same way the values are taken.

## The kit: parts the project draws its own way

Every component and every frame is drawn from a part: a small template of HTML. The skill
has a default for each. A project puts its own into `source/kit.html`, one template per
part it draws differently, and the mock-ups and the samples of this guide are then drawn
with it. What a screen is (its items, actions, messages, blocks) does not change; only the
markup around the values does.

```
python3 <skill-dir>/scripts/render_spec.py docs/design/ui --kit              # every part, as it is by default
python3 <skill-dir>/scripts/render_spec.py docs/design/ui --kit select table # only these
```

The command prints each part with the values it is given and the ones it must keep. Copy
the part you need into `source/kit.html` and change it:

```html
<template data-part="select">
<div class="ui-select-box"><div class="ui-select{{#empty}} is-empty{{/empty}}"><span class="ui-select-value">{{shown}}</span>
<i class="ui-icon ui-icon--unfold"></i></div>{{#open}}<div class="ui-options">{{#options}}
<div class="ui-option{{#selected}} is-selected{{/selected}}">{{label}}</div>{{/options}}</div>{{/open}}</div>
</template>
```

- `{{name}}` is a value, escaped. `{{{name}}}` is markup the renderer made (another part,
  an icon, the number of an item). `{{#name}}...{{/name}}` repeats for each entry of a list,
  or shows once when the value is set; `{{^name}}...{{/name}}` shows when it is not.
- A part uses only the values it is given and keeps the ones the command marks as "must
  keep", so that nothing of a screen can be left out by a template. The renderer refuses a
  part that breaks this and draws the default in its place.
- A part is markup and classes. It loads and runs nothing: no script, no event handler, no
  link or address, no style element. Style goes into `extra.css`, with classes of your own
  that start with `ui-`.
- Parts: the controls (`button`, `input`, `joined`, `select`, `textarea`, `checks`,
  `display`, `badge`, `link`), what holds them (`field`, `field_check`, `detail`, `form`,
  `details`, `toolbar`, `actions`), the blocks (`heading`, `text`, `alert`, `breadcrumb`,
  `tabs`, `table`, `empty`, `card`, `pagination`, `modal`, `toast`, `dialog`), the frames
  (`frame_top`, `frame_side`, `frame_plain`, `frame_mobile`, `page_tabs`, `tab_bar`) and
  `icon`.

**For a product that is already built**, this is where its components are taken over. For
each component the product has, read its code (the markup it renders and the classes on
it), and when the default part does not draw the same thing, write the part: the user box
at the foot of the menu, the header of a table column, the select, the tab of an open
screen. Take the structure from the code; do not invent one. Keep the parts few: a part is
written because the product differs, not to restyle.

**For a product that is not built**, leave `kit.html` out. The default kit is the design
until the customer's designer says otherwise.

One screen never gets markup of its own. A difference between two screens is a difference
in their blocks and items; a difference in how a component looks is a part, for every
screen.

## project.json

```json
{
  "title": "Online shop: common UI design",
  "lang": "en",
  "status": "draft",
  "summary": "The colours, type, components and page frames every screen is drawn with.",
  "basis": [
    { "what": "Customer brand guide 2026: brand colour and typeface", "ref": "docs/inbox/brand-guide-2026.pdf" },
    { "what": "Everything the guide does not cover is proposed by the project team." }
  ]
}
```

`basis` is required and honest: what the design was taken from, and what was not given and
is therefore proposed. `status` becomes `confirmed`, with `confirmed_by` and
`confirmed_on`, only when the user says the customer agreed.

## Render and confirm

```bash
python3 <skill-dir>/scripts/render_spec.py docs/design/ui            # ui.css, ui.html, ui.md
python3 <skill-dir>/scripts/render_spec.py docs/design/ui --check
```

`<skill-dir>` is the folder this file is in. Python 3, standard library only. Open
`ui.html` and look at it before showing it: every component is drawn in its states, every
frame with sample content. Then tell the user which values come from the customer and
which are proposals, and any contrast that falls short.

The guide is what the customer confirms. After that, a change to a token changes every
mock-up at once, which is the point; make it here, never in a single screen.

## The contract with the mock-ups

Mock-ups are HTML that carries the class `ui` on its outermost element and uses the class
names of `ui.css` and nothing of their own: `ui-button ui-button--primary`, `ui-field`,
`ui-table`, `ui-frame ui-frame--app`, and so on. The guide shows the markup of each
component: search `ui.html` for the class name (`grep -n 'ui-table' ui.html`) and read that
piece only, not the whole file. A mock-up that needs a style which is not there
is a sign that a component or a token is missing: add it here, with its rule, instead of
styling the one screen.

Labels of the guide exist for English, Korean and Japanese; for another language give them
in a `labels` object in `project.json`, using `labels/en.json` as the list of keys.

## Written to be read

People build from this document, so it has to be read, not only complete. Detailed does not
mean long paragraphs: a cell that lists ten things in one run of text is not read, and a
change to one of them cannot be seen.

- One statement per entry: a sentence or two. The renderer refuses a paragraph over 300
  characters in the source.
- Particulars go one by one, as separate entries or list items, not strung together with
  commas and brackets.
- Say a thing once, in the place it belongs, and refer to it from elsewhere.

## Language

Write the source in the language the user works in.

One document, one language. Everything a person reads is in the language of
`project.json` (`lang`); ids, keys, codes, names of products and technologies, and names
in code or in the database stay as they are. Material in another language is taken over in
the document's language, not pasted.

The renderer warns about text that is probably in another language (letters of another
script, a sentence with no letter of the document's language). It cannot judge wording. A name that stays as it is written (a product, a brand, a term of the customer) is listed under `keep_as_written` in `project.json`, and the warning leaves it alone.
So after writing or changing the document, read the rendered result once only for
language, apart from checking the content: mixed languages, a term written two ways, a
sentence translated word for word. Where the tool can start a separate agent, give this
reading to one that did not write the document, with the rendered Markdown and the
language; correct what it reports in the source and render again. In Claude Code the
plugin brings this reader as the agent `dev-docs:language-reviewer`.

## When the customer has its own format

Before delivering, look at `docs/formats/` (the index `docs/INDEX.md` lists the formats;
this document is the kind `ui`). When a writing process applies, write and confirm
the source here as always, then make the customer's document by following that
`process.md`. When the customer has a format and no process exists yet, run
`adopt-company-format` first. With no company format, the document rendered here is the
deliverable.

## What not to do

- Do not invent a brand. Propose, mark it as proposed, and get it confirmed.
- Do not take colours from a screenshot by eye when the values can be read.
- Do not write or say that the user asked for a value they did not ask for. A proposal of
  yours is named as yours.
- Do not propose a value the built product already has. Read it from the code and name the
  file; a change to it is a proposal shown beside the present value.
- Do not embed font files or other licensed assets.
- Do not add components or frames no screen needs yet.
- Do not edit `ui.css`, `ui.html` or `ui.md`.
