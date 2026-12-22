---
name: draw-screens-in-design-tool
description: Draws the screens of the screen design in the customer's design tool (Figma, or another tool this session is connected to) and records that the look of those screens lives there from then on. Use when the user asks for the mock-ups in Figma or in another design tool ("make it in Figma", "put the screens into our design file"), or asks to bring the document in line with what was changed in the tool. It draws only what the screen design defines, keeps the ids of what it drew so that the file is not searched again, and never claims a drawing it could not make. When the session has no connection to the tool, it says which connection is missing and offers the mock-ups of write-screen-design-html instead. Not for writing the screen design itself (write-screen-design-html) and not for the colours and components of the project (define-ui-design).
compatibility: Requires Python 3.9 or later on the PATH. Standard library only, nothing to install. Drawing needs a connection to the design tool (an MCP server or a connector) in the session; without one the skill still reports and records.
---

# Screens in a design tool

If `python3` does not run (on Windows try `python` or `py -3` in its place), tell the user
that Python 3.9 or later is needed and stop.

Some teams want the mock-ups in their design tool, because a designer will go on from
there. This skill takes the screens of the screen design (`docs/design/screens/`) into that
tool once, and from then on the tool holds the look of those screens while the document
keeps holding what each screen is for, its items, its actions and its messages.

It is used only when the user asks for the design tool. Without that request, the mock-ups
the screen design assembles itself are the mock-ups.

## Three rules

- **Draw what the design defines.** Every item, action, message and state comes from the
  source of the screen design, and every colour, size and component from the common UI
  design. Something the drawing seems to need and the design lacks is a gap in the design:
  say so and have it settled there (`write-screen-design-html`, `define-ui-design`). Do
  not add it in the tool.
- **Never claim a drawing that was not made.** No connection, no write access, an error
  from the tool: say exactly that. An HTML mock-up is not "the Figma version".
- **One place for each thing.** After the hand-over the look is changed in the tool, and
  the definition in the document. Neither is copied into the other by guessing.

## 1. Is there a connection?

Look at the tools of this session for the design tool the user named: an MCP server or a
connector whose tools can create or change content in it. Reading tools alone are not
enough to draw.

| What the session has | What to do |
|---|---|
| Tools that can write to the tool | Go on with step 2 |
| Tools that can only read | Say that this connection cannot draw. Offer: the user (or their designer) draws from the brief of step 3, and this skill records the result (step 5) |
| No tools for it | Say that the session is not connected to the tool, and that connecting it is done in the settings of the AI tool in use, with the design tool's official MCP server or connector. Offer the mock-ups of `write-screen-design-html` meanwhile, and to draw once the connection is there. Do not look for another way in (a browser, an API key in a script) unless the user asks for it |

The user named no tool, or one you have no connection for while another is connected: ask
which one is meant. Do not draw in a tool because it happens to be connected.

## 2. Read the tool's own instructions first

A connection brings its own instructions, and often skills of its own that must be read
before its writing tools are used (the official Figma server, for one, requires this).
Read them now and follow them for everything that happens inside the tool: how a file is
opened, how content is created, what must be called first. This skill does not repeat
them, because they change with the tool; where they and this skill differ about how to
operate the tool, they are right. What is drawn, where the result is recorded and what is
reported stay as this skill says.

## 3. Settle where and what

Ask, and do not assume:

- **Where.** Which file, and which page or section of it. A new file is created only when
  the user says so. Nothing that is already in the file is changed or removed: the
  drawings go to a place of their own.
- **Which screens.** All, or the ones named. A screen whose design still waits on a
  decision can be drawn; tell the user what waits on it.
- **The customer's own library.** When the file or the team has a design system of its
  own (components, variables, styles), ask whether the screens are built from it. If yes,
  use its components where the common UI design names the same kind, and tell the user
  where the two differ (a colour, a component that does not exist); do not choose
  silently. If no, the tokens and components of the common UI design are created in the
  file first.

Then print what is to be drawn:

```bash
python3 <skill-dir>/scripts/handover.py brief docs/design/screens              # every screen
python3 <skill-dir>/scripts/handover.py brief docs/design/screens SCR-ORD-020  # the ones named
python3 <skill-dir>/scripts/handover.py status docs/design/screens             # where the look of each screen lives now
```

`<skill-dir>` is the folder this file is in. The brief lists the tokens, the components
with the rule for each, the frames, and for every screen its blocks from top to bottom
with each item (label, kind, what it shows), each action, and every state with the
messages it shows. Draw from this list, block by block, so that nothing is left out and
nothing is added. The mock-up pictures of the screen design
(`docs/design/screens/screen/<id>/mock/`) show the intended arrangement; look at them when
a block's arrangement is not clear from the list.

## 4. Draw

In this order, each with the tool's own way of doing it:

1. **Tokens**, when the customer's library is not used: the colours, the type and the
   spacing of the common UI design, as the tool's variables or styles, under the names the
   design gives them.
2. **Components** the screens use, each once, as a component of the tool.
3. **Each screen, once per state**: the default state and every state of the brief, named
   with the screen id and the state (`SCR-ORD-020 / refused`), so that a frame can be
   found from the document and the other way round. Texts are those of the design, in its
   language. Sample values are those of the design.

After each screen, look at what was made (a screenshot from the tool) and compare it with
the brief: every item, action and message of that state is there, and nothing else is.
Correct what differs before going on.

### Keep the ids

Finding something again in a large design file costs many calls. So what will be needed
again is written down the moment it is made or found:

```bash
# once per project: the file, and the shared things
python3 <skill-dir>/scripts/handover.py tool docs/design/screens --tool Figma --file <file key> \
    --id page=<id> --id variables=<id> --id component.button=<id>
```

The names are free; use ones a later reader understands (`page`, `variables`,
`component.table`). The ids of the drawings of a screen are kept with the screen in step
5. `brief` and `status` show what is kept, and the next session goes straight to those
ids. An id the tool no longer knows (somebody deleted or rebuilt the frame) is told to the
user and corrected with `--id` or `--forget`; never guess another id, and never draw a
second copy because the first was not found.

## 5. Record the hand-over

Export one picture per state from the tool (its own export or screenshot; do not redraw
or photograph the screen), then:

```bash
python3 <skill-dir>/scripts/handover.py record docs/design/screens SCR-ORD-020 --tool Figma \
    --ref "<link to the frame>" --files SCR-ORD-020.png SCR-ORD-020-refused.png \
    --node default=<id> --node refused=<id> \
    --by "<who>" --note "<history line, in the language of the document>"
python3 <screen design skill dir>/scripts/render_spec.py docs/design/screens
```

It copies the pictures beside the screen file, writes `design` (the tool, the link, the
pictures, the ids by state, and since when) and one history line, and changes nothing else
of the screen. The screen design then shows the pictures of the tool in place of its own
mock-up; items, actions and messages stay as they were. For a tool other than Figma give
its name in `--tool`; the rest is the same.

A screen that was confirmed with the mock-up is not confirmed with the new picture by
this: tell the user, who decides.

Record a screen only when its drawing is complete and was compared. A screen drawn halfway
is reported as such and not recorded.

## 6. Afterwards: who changes what

| What changes | Where it is changed | Then |
|---|---|---|
| The look: arrangement, spacing, a nicer table | In the tool, by whoever designs | Export the picture again and `record` with the same names and `--replace` |
| The definition: an item, a rule, an action, a message, a state | In the screen design, with the user (`write-screen-design-html`) | The drawing follows: change it in the tool at the kept id, export, `record` |
| A colour, a component of the whole product | In the common UI design (`define-ui-design`), or in the customer's library when that is the source | Tell the user which of the two holds it; do not keep both |

When asked to bring the document in line with the tool, read the frames at the kept ids
and compare them with the definition: an item or a button in one and not in the other, a
different text. Report every difference and let the user say which side is right. A
difference is never settled by taking the tool's version into the document unasked: a
field a designer added may be a requirement nobody agreed.

## Report

Say at the end: which screens and states were drawn and where (the link), which were not
and why, what the drawing showed to be missing in the design, which ids were kept, and
what the user has to decide (confirmation, differences from their library).

## What not to do

- Do not draw without being asked for the design tool, and not in a tool the user did not
  name.
- Do not add, rename or drop an item, an action or a message while drawing.
- Do not change or delete anything in the file that this skill did not make.
- Do not write a token, a key or a password of the design tool anywhere in the project.
- Do not record a hand-over for a drawing that does not exist or was not compared.
- Do not edit the pictures; export them again.
