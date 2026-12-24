# Step 3: place each requirement

Where a requirement belongs (its area and topic), who acts in it, and what kind it is.

## Area

An area is what the requirement is about: member, order, payment. It is a property of the
requirement itself and does not change, which is why the area code is part of the id. Decide
it by the thing the requirement concerns, not by where it happens: changing a member's
address from the order screen is still about the member's information.

Areas are defined in `areas.json`. Work with the existing list. Propose a new area only when
a requirement is about something no existing area covers, and confirm it with the user before
adding it. One area, by convention `common`, holds requirements on the system as a whole that
belong to no single subject, such as overall performance or security rules.

## Topic

When an area grows, its requirements fall into natural groups (sign-up, profile). A topic is
such a group: a subfolder inside the area, listed under the area in `areas.json`. Introduce a
topic when it makes an area easier to find things in, and feel free to regroup later. Topics
are only a way of filing: a requirement's id does not contain its topic, so moving a file to
another topic changes nothing else.

## Actor

Every requirement names the actor who acts: a kind of user, another system, or "the system"
itself for behaviour nobody triggers. Actors are defined once in `actors.json`, and a
requirement uses exactly one of those names. Before adding an actor, check whether an existing
one means the same thing under another word (member, customer, user); two names for one actor
is how requirements start to contradict each other. If the material does not say who acts,
do not guess: ask.

## Category

| `category` | What it states |
|---|---|
| `business` | A goal or rule of the business that the system serves |
| `functional` | Something an actor must be able to do, or the system must do |
| `nonfunctional` | How well the system must do it; needs a `quality` (see `nonfunctional.md`) |
| `interface` | What must be exchanged with another system or organization |
| `domain` | A rule or definition of the subject matter that holds regardless of the system |
| `constraint` | A limit on the solution imposed from outside: law, budget, platform, deadline |

Unlike the area, the category can change as understanding improves, so it is a field and not
part of the id.
