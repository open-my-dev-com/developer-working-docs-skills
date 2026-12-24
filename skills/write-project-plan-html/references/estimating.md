# How the effort is estimated

Person-months, the buffer and the people of a phase. Read it before you estimate or change an estimate.

## How the effort is estimated

Effort is in person-months, in steps the user is comfortable with (0.5, 0.2). One
person-month is one person working one month. The buffer is in the same unit. The document
writes the unit beside every figure and in every column heading.

The work is done together with AI coding tools, and the estimates are made on that footing
from the start. State this once, as a premise of the plan. Do not put a conventional
estimate beside it and do not write how much was saved.

An estimate is your proposal, and the user decides.

1. Read what exists for the task: the requirements, their acceptance criteria, the process,
   the architecture, the database design. Count what can be counted (screens, tables,
   interfaces, steps).
2. Propose a figure and say what it rests on. Lean to the generous side; a plan that is too
   tight does more harm than one with room in it.
3. When the user is sure, write `months`. When they are not, write `min` and `max`; the
   schedule uses the high end.
4. **When the user cannot say either**, do not stop and do not guess in silence. Talk it
   through: what is known, what it resembles, what would make it larger. Agree on a figure
   for now, write it with `"provisional": true`, and write in `revisit` when it is looked at
   again (after which design, at which milestone). The document lists these separately.
5. When the estimate depends on an answer nobody present has (a provider not chosen, a rule
   not decided), register a question and put its id under `decisions`. Give a range that
   covers both answers when you can; the task then shows as waiting.

Never write a figure from memory of what such work "normally" takes without saying that
this is where it comes from.

### Buffer

Slack is one visible line per phase, never hidden inside the tasks. The user sets how much:
ask, and write `buffer` with `percent` or `months` and the `reason`. There is no default.
A plan cannot be confirmed until every phase says how much it holds; 0 is an answer.

### People

How long the plan takes depends on who works on it. Each phase has a `team`: the roles, how
many people in each (0.5 for half of someone's time), and the names when they are known. A
bare head count is not enough; the reader has to see who the plan counts on.

Read the team from `AGENTS.md` or `CLAUDE.md` when it is there, show it to the user, and
ask whether it holds for this plan. Write who confirmed it and when in `team_basis`. Do not
name the file in the plan: the document may go to the customer, and a file name tells them
nothing. The same goes for `premises`, `basis` and `reason`.

A task takes one person unless it says otherwise; the renderer never puts more people to
work at once than the team has.

When the team is not decided yet, do the same as with an estimate nobody is sure of:

1. **Settle it for now.** Talk it through with the user and agree on a team to plan with.
   Write it with `"provisional": true` and `revisit` in `team_basis` (after the contract, at
   kickoff). The dates are worked out from it and the document marks the team as provisional.
2. **Somebody else decides** (the company, the customer). Register the question and list
   its id under the phase's `decisions`, next to the provisional team. The plan cannot be
   confirmed until the answer is in.
3. **No team can even be assumed.** Leave `team` out and list the question's id under
   `decisions`. The effort of the phase stands; its dates, and those of every phase after
   it, are shown as waiting for the team. Do not put in a number just to get dates.
