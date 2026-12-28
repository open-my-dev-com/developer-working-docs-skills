# frames.json

The frames: what surrounds the content of a screen. Read it before you write or change `frames.json`.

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
the frame it sits in, so define one per kind of place the product has, no more. The kind
says what stands around the content, not what the product is: a `bare` frame with a size
is any surface with nothing around it.

A frame gives the size of its surface when the surface has one, `width` and `height` in
px, together:

```json
{ "key": "display", "kind": "bare", "name": "Counter display", "use": "The display above the pick-up counter.",
  "width": 1920, "height": 1080, "sample": { "title": "Orders ready", "components": ["order_call"] } }
```

- `width`, `height`: the mock-up of every screen in the frame is drawn at this size, and
  the guide shows it beside the name. Leave both out for a surface whose size varies; the
  size usual for the kind is then used (1280 by 800 for `app` and `plain`, 1280 by 720 for
  `bare`, 375 by 760 for `mobile`), and one screen may still give its own. Take the size
  from `shown_on` of `project.json`; do not guess one.
- `sample`: what the picture of the frame in the guide shows: `title`, and `components`,
  the kinds of `components.json` drawn under it. Without it the picture shows the title of
  the project's sample and one or two components a frame of its kind usually holds, of
  those the project lists. Nothing the project does not list is drawn.

A product is often shown on surfaces that are read and operated differently: one at a
desk, one held in a hand, one on a wall across the room, one a few centimetres wide. The
colours, the typeface and the components are the product's and stay the same on all of
them. What differs is given by the frame:

```json
{ "key": "display", "kind": "bare", "name": "Counter display", "use": "The display above the pick-up counter.",
  "width": 1920, "height": 1080, "scroll": false, "font": { "size": 40 }, "shape": { "space": 10 } }
```

- `font`: `{ "size": px }`, the size of body text on this surface. Every size of type in the
  frame follows from it, as it does from `font.size` of `tokens.json` elsewhere.
- `shape`: what differs on this surface, in px: `radius`, `space`, `nav_width`,
  `header_height`, `control_height`. A frame that gives its own size of type and not these
  heights and widths has them follow its type.
- `scroll`: `false` for a surface that shows only what fits and cannot be scrolled (a
  display, a panel of a device). Needs `width` and `height`. The mock-up of a screen in
  such a frame is cut at that height, as the product would cut it, and the screen design
  warns when a screen holds more than fits.

Give these only where the surface differs from the product's usual one, and take each
value from `shown_on` (how far it is read from, how it is operated); do not guess. A frame
that gives none of them is drawn with `tokens.json` as it is. The guide draws a frame
with a size whole, made smaller to fit the page, so that its proportions are seen.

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
