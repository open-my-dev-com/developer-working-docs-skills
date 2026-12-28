# Layout blocks

The blocks a `layout` is made of, and the fields of each. Read it before you write or change the `layout` of a screen.

## Layout blocks

From top to bottom, `layout` lists blocks:

| `type` | Shows | Fields |
|---|---|---|
| `heading` | The title, with buttons beside it | `text`, `level` (1 or 2), `actions`, `note` (the line under the title) |
| `text` | A sentence | `text`, `muted` |
| `alert` | A message that is always there | `message` (a message key), or `text` and `tone` |
| `breadcrumb` | Where the screen is | `path` |
| `tabs` | Tabs, and what each shows | `tabs`, `current`, `panels` (the blocks of each tab, by its name) |
| `toolbar` | Conditions or small controls in a row | `fields`, `actions`, `text` (shown at the left, such as the number of rows), `plain` (no box), `labels` (`false` for controls that need no label), `actions_at` (`start`), `order` (fields and actions mixed, by key) |
| `form` | Input items with labels | `fields`, `columns_count`, `wide` (fields that take a whole row) |
| `details` | Items shown as label and value | `items`, `columns_count`, `labels` (`false`: the items stand without their labels, for a thing that names itself) |
| `table` | A list; a column whose item is an input kind is drawn as an input in every row | `columns` (item keys), `actions` (per row), `actions_at`, `actions_label`, `rows`, `empty_text`, `levels` (a tree: the depth of each row, from 0) |
| `card` | A bordered group | `title`, `blocks`, `fold` (`true` when it can be folded away), `rule` (`true` or `false` when this card differs from the look of cards: a line under its title) |
| `actions` | A row of buttons | `actions`, `align` (`end`, `between`) |
| `pagination`, `empty` | Paging (`style`: `arrows` for previous and next only); an empty state | `text` for `empty` |
| `area` | A named place for what no block draws: a view of something moving or drawn (a map, a chart, a preview, a scene), a picture, a region another program fills. Say what is there in `name`, and what matters about it in `note` | `name`, `note`, `height` (pixels), `blocks` (what is shown inside it) |
| `stage` | A surface of a fixed shape on which things are placed, not stacked: a full-screen view with things over it, a display, a dashboard wall | `ratio` (`16:9`), `regions`: each has `at` (`top-left`, `top`, `top-right`, `left`, `center`, `right`, `bottom-left`, `bottom`, `bottom-right`, `fill`), `blocks`, and optionally `width`, `height` (`30%`, `240px`) and `name` |
| `modal` | A dialog over the whole screen | `title`, `note`, `close` (`true` for a close mark), `blocks`, `in_states` (the states it shows in), `width` |

**Stacked or placed.** Most screens are read from top to bottom, and the blocks above are
enough. Use a `stage` when where a thing sits is part of the design: a view that fills the
screen with a few things at its edges, a display read from a distance, a screen whose
shape is fixed. Put the same blocks into its regions; items and actions keep their
numbers. A region `at` `fill` covers the whole stage and is written first; the others
sit over it. Apart from that, keep regions clear of each other (give them a `width`): the
renderer does not know where two of them meet, so look at the picture. Use an `area` for the part no block can draw, and write the items a user reads or
changes inside it as items all the same, in blocks inside the area. A screen is drawn
at the size its frame gives in the common UI design, or at the size usual for the kind of
frame when the frame gives none, and with the type and shape of the frame when the frame
has its own. A stage that is all a frame without menus holds reaches the edges of the
surface. In a frame that does not scroll the picture is cut at the height of the surface,
and the render warns when a screen holds more than fits: tell the user and settle with
them what leaves the screen; do not make the type smaller to fit it in. Give the screen its own `width` and `height` (pixels)
only when it differs from its frame.

**What starts an action** is not always a button. An action that is started by a key, a
gesture, a controller, a voice command, a sensor, a timer or the opening of the screen
says so in `trigger`, and is then placed in no block.

Items and actions are numbered in the order the layout shows them, and the items table is
grouped by where they are (tab, card, dialog), so a screen with many items still reads
from top to bottom.
