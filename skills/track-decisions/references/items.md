# The files of the register

Every field of a question and of a proposal, with an example of each, and `project.json`. Read it before you write or change an item.

## Contents

- A question
- A proposal
- project.json

## A question

```json
{ "id": "DEC-004", "kind": "question", "status": "waiting",
  "title": "Stock on the shelf is less than the order",
  "question": "When the stock on the shelf is less than the order says, who tells the member, and is the rest of the order still shipped?",
  "context": "The order process (BP-ORD-004, step 2) assumes the shelf holds what the stock list says. The warehouse team said in the meeting of 2026-12-08 that counts are off for about one order in fifty. Nothing agreed so far says what happens then. Until this is answered the step is drawn as if stock were always there, and REQ-ORD-006 (partial shipment) cannot be written.",
  "options": [
    { "name": "Ship what is there, tell the member", "pros": ["The member gets most of the order on time."],
      "cons": ["Two parcels for one order: shipping is paid twice.", "The shop needs a way to refund or re-send the rest."] },
    { "name": "Hold the whole order until stock is back", "pros": ["One parcel, no partial refund."],
      "cons": ["The member waits without knowing how long.", "Someone has to watch held orders."] } ],
  "recommended": "Ship what is there, tell the member",
  "reason": "The customer's complaint statistics name late delivery first; a held order is late by definition.",
  "waiting_on": ["Customer: warehouse team", "Customer: purchasing team"],
  "raised": { "on": "2026-12-08", "by": "Kim", "doc": "process", "where": "BP-ORD-004 2",
              "source": { "kind": "interview", "label": "Conversation with Kim, 2026-12-08" } } }
```

**The item has to stand without the conversation it came from.** Whoever answers opens the
register days later, or was never in the conversation. If they have to ask "why is this a
question at all?" or "what happens if I say A?", the item is not finished. What you
explained to the user when the question came up belongs in the item, not only in the chat.

- `question`: one question that can be answered as it stands, with the detail inside it.
  "Stock mismatch to be checked" is not a question. If there are two unrelated questions,
  make two items; if one cannot be answered without the other, keep them together.
- `context`: why this is a question. **Write it as a list of short statements, one fact
  each, one sentence each**, so that the person who answers takes it in at a glance and does
  not have to read a paragraph to find the point:

  ```json
  "context": [
    "REQ-ORD-004 says an order can be cancelled until it is shipped.",
    "The code also lets a shipped order be cancelled (issue 212).",
    "Today support cancels shipped orders by hand, about ten a week.",
    "The cancel screen (SCR-ORD-030) cannot be designed until this is answered."
  ]
  ```

  In this order where it applies: what is known and from where; where the sources stop or
  contradict each other (name them: the issue says this, the code does that); how it works
  today or what was assumed meanwhile; what cannot be written or built until it is answered
  (name the requirement, the step, the screen). Four or five statements are enough; what
  does not help to answer is left out. **Give what the answer depends on.** When the right
  option turns on a fact (which other failures can happen here, how often, what it costs),
  find the fact before asking and state it; a user who has to ask "when else does this
  happen?" was sent a question too early. Use the word the user uses for a thing, and where
  the documents have another name for it, give both once ("the delivery note (the shipping slip in the code)"). A text with line breaks is read the same way, one
  statement per line. A question without `context` gets a warning from the renderer, and so
  does a statement too long to take in at a glance.
- `options`: when the answer is a choice, the choices, each with what follows from it
  (`pros`, `cons`), exactly as for a proposal. "As it is now" is an option when the thing
  exists. Write a question that could be answered with yes or no as a choice between two
  named answers instead: "yes" and "no" do not say what they mean when the item is read
  again later, and the name of an option does. When you put the item to the user, offer the
  options as A, B, C. The options differ in substance: "leave it" against "change it" names
  no option until it says what the change is. Leave them out only for a question whose answer is a fact (a name, a number, a
  date) and not a choice.
- `recommended` and `reason`: which answer you would give and why, when you have a view.
  Say so plainly; the person can still answer otherwise. Do not recommend when you have no
  ground for it.
- `title`: a few words naming the matter, for lists: what is asked or proposed ("Stock short at picking"), not the step, screen or requirement it came up at. Two items never share a title.
- `waiting_on`: who has to answer, as specifically as is known (a team, a role, a name).
  Ask the user who that is when it is not clear. Use the same wording for the same party
  every time; the document groups by it. When the requirements have a `stakeholders.json`,
  use the names in it.
- `needed_by`: optional. When the answer is needed and why: `{ "on": "2026-12-20", "because":
  "W-5-1 cannot start without the payment provider" }`. Write it only when something real
  depends on the date (a task of the plan, a milestone, another party's deadline); do not
  invent urgency. An item whose day has passed is marked overdue, and the page can list the
  waiting items by this day, the earliest first.
- `raised`: when, by whom, in which document (`requirements`, `process`, `architecture`,
  `database`, `plan`, `ui`, `screen`, `environment`, `operation`, `api`, `codes`, `rules`, `discussion`, `test`, `other`) and `where` in it (an id, a step, a component),
  and the `source` where it came up.

## A proposal

```json
{ "id": "DEC-002", "kind": "proposal", "status": "waiting",
  "title": "Server language: Java 21 instead of the in-house Java 8",
  "summary": "The in-house standard says Java 8. Current frameworks no longer run on it, so we propose Java 21 for this system.",
  "context": "REQ-COM-005 says server applications are written in Java 8. Spring Boot 3 and later need Java 17 or later.",
  "options": [
    { "name": "Java 8", "pros": ["Matches the customer's other systems."],
      "cons": ["Frameworks that still run on it get no free security updates."],
      "cost": "A paid support contract for the framework", "operations": "Same as today" },
    { "name": "Java 21", "pros": ["Runs current frameworks, with free security updates."],
      "cons": ["Differs from the in-house standard."], "cost": "None extra", "operations": "One new runtime to learn" } ],
  "recommended": "Java 21",
  "reason": "The system is new and will run for years; starting on a version already out of free support adds cost every year.",
  "checked": [ { "what": "Java version Spring Boot 3 needs", "ref": "https://docs.spring.io/spring-boot/system-requirements.html", "on": "2026-12-01" } ],
  "waiting_on": ["Customer: information systems team"],
  "raised": { "on": "2026-12-02", "by": "Kim", "doc": "architecture", "where": "component: Shop API",
              "source": { "kind": "interview", "label": "Conversation with Kim, 2026-12-02" } } }
```

- `summary`: what is proposed, in two or three sentences a person outside IT understands.
  This is what the approver reads first.
- `context`: the situation that makes it a matter at all.
- `options`: when there are real alternatives, at least two, each with what it gains
  (`pros`) and what it costs or risks (`cons`), and where it matters `cost` and
  `operations` (the work to run it). An option with no drawback has not been looked at. A
  small proposal with no real alternative (add a creation date to a table) has no options.
- `recommended` and `reason`: which one you recommend and why, for this situation.
- `checked`: what you looked up and where and when (versions, prices, support dates).
  Never from memory.

## project.json

```json
{ "title": "Online shop: decisions needed", "lang": "en" }
```

`lang` picks the labels; `en`, `ko` and `ja` are provided. For another language, give every
label in a `labels` object in `project.json`, using `labels/en.json` as the list of keys.
Write the items in the language of the requirements. Ids and keys stay in ASCII.
