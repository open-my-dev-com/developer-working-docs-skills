# The kit: parts the project draws its own way

How a project replaces the default drawing of a component or a frame. Read it before you write or change `source/kit.html`.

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

**A component of the project's own** (`components.md`) is drawn by a part named after its
kind. There is no default to copy; write it:

```html
<template data-part="order_steps">
<ol class="ui-steps">{{#steps}}<li class="ui-step{{#done}} is-done{{/done}}{{#current}} is-current{{/current}}">{{label}}</li>{{/steps}}</ol>
</template>
```

- It is given `name` (of the component), `label` and `value` (of the item of the screen),
  `tone`, `disabled`, and what the component names under `takes`. Inside a list it is given
  the names the entries of the list have in the component's `sample`.
- The component is listed in `components.json` first; a part for a kind that is not listed
  there is refused. The rules above hold for it as for every part.
- Its classes start with `ui-` and are styled in `extra.css`, from the tokens
  (`var(--ui-primary)`, `var(--ui-space)`), so that a change of a token reaches it.
- Without a part the component is drawn as a box with its name and value.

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
