# tokens.json

The few values everything else is derived from. Read it before you write or change `tokens.json`.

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
- `font.size` is the body size in px; headings and small text are derived from it. It is
  what is read at the distance the product is read from (`shown_on` of `project.json`):
  text held in the hand, text at arm's length and text read from across a room differ
  several times over. Ask, or read it from the product; do not start from the size a desk
  screen has. The renderer takes 6 to 96 and refuses only what is a slip of the hand.
  `font.family` names fonts, it does not ship them. A font that is not installed where the
  mock-up is opened falls back to the next in the list, so end the list with system fonts,
  and do not embed font files: they are licensed.
- `shape.space` is the step every gap and padding is a multiple of; `shape.radius` the
  corner radius.
- `shape.nav_width`, `shape.header_height` and `shape.control_height` are the width of the
  side menu, the height of the header and the height of inputs and buttons in px. Leave
  them out and they are derived from `font.size`; give them when the product is built or
  the customer's guide states them. A product with small, dense controls looks nothing like
  its mock-up until `control_height` is right, and what is pressed with a finger or from
  a distance needs more height than what is clicked with a pointer.
- `from` in `font` and in `shape` is an object with a text per value (`family`, `size`;
  `radius`, `space`, `nav_width`, `header_height`, `control_height`): where that value was taken from. A plain
  text in `font.from` is about `font.family`. The guide shows every value with its source,
  and "proposed" where there is none.

The renderer computes the contrast of the text colours where the style sheet uses them
(body and muted text on the background and on the surface, text on the primary colour,
links and error text on both) and warns below
4.5:1, the least WCAG 2 asks of body text. Pass the warning on. Whether a brand colour that
falls short is kept is the customer's decision, not yours; do not quietly darken it.
