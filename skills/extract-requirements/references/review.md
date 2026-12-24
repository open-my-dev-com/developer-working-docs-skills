# Step 4: go through them with the user

How the business requirements and then the candidates are shown to the user, what is asked, and what each answer leads to.

## 4. Go through them with the user

Show the **business requirements first**, on their own, one area at a time. This is the
part the user has to read attentively, so each one is given whole, not as a row of a table
with a count beside it:

- the statement, and who it is for,
- **why**: the reason, and where it comes from (which document, which answer of the user).
  A business requirement shown without its reason cannot be judged,
- what is built for it, in a phrase, and **what is missing, by name**. "Partly built" says
  nothing; "placing and cancelling an order are built, changing the delivery address is not" does,
- what you are unsure of: where you inferred, where two sources pull apart, where the
  wording could mean two things.

**A draft is put up for reading, not for a vote.** Do not ask "A: agree as shown, B: there is
something to change": that is yes or no with letters on it, and it asks the user to approve
several statements at once without anything to weigh. Say instead what you need from them:
the specific points you are unsure of, each as a real question (see below), and then "tell
me what is wrong or missing in the rest". Silence about the rest is not agreement: what the
user did not speak to stays `unreviewed`.

Do not mix areas in one round. The business requirements of the order area, of the
member area and of the product as a whole are three readings, not one message.

Then the functions, grouped by the business requirement they serve, with "built, purpose
not known" as the last group: the statement, where it was read from, built or not. Ask, for
the area as a whole and not item by item unless they want to:

- which of these were meant, and on whose word,
- which are accidents or leftovers (these are not requirements; if the code should change,
  that is an issue for the user to raise, not a requirement),
- what the system should do that is missing from the list.

Only what the user confirms moves past `unreviewed`. What they do not know becomes a
question in the register, waiting on whoever does know.

**The document does not wait for the questions.** As soon as the user has said which
candidates are accidents and what is missing, write the rest (step 5): every requirement as
the code behaves, `unreviewed`, with the open point registered and named in it. The user
then has a document to read while the questions are answered, and each answer changes the
requirement it concerns and its status, with a history entry saying on whose word. Do not
hold the whole area back until the last question is settled. Only a candidate the user calls
an accident is left unwritten.

**Reading and asking are two different turns.** Do not send one long message with the draft
and the questions spread through it: the user has to read a hundred lines, keep four
questions in mind and scroll back to answer them. Instead:

1. **What is to be read goes into the document.** Write the business requirements as
   `unreviewed` requirements and render (step 5 allows this from the start), then tell the
   user in a few lines where the page is and what is in it: how many, which are not built,
   and how many points you want to ask about. A long draft pasted into the chat is read once
   and lost; the page stays.
2. **Then ask, one question at a time**, and wait for the answer before the next. When the
   tool has a way to put a question with answers to pick from (`AskUserQuestion` in Claude Code, `ask_user` in Gemini CLI, `request_user_input` in Codex where the mode offers it, the question dialog of Antigravity), use it: the user picks instead of typing "1A, 2B", and can still write
   something else. Give each option a short name and, in its description, what follows from
   it; put the context in the question or just before it. Look at the tools you have rather than at the name of the product: the
   dialog may be switched off or bound to a mode. Without it, one question per message, in
   the same form.
3. Several questions together only when the user asked for that, or when they are so light
   and so alike that one glance answers them all (three flags of the same kind); with the
   question tool, at most what it shows on one screen.

An area read from code throws up many open points. Go by their weight:

- **A question that needs thought is asked alone.** One where the sources contradict each
  other, where the answer changes several requirements, or where the user has to weigh
  consequences: one message, one question. Give what each source says, what the code does
  today, the answers to choose from (A, B, ...) with what follows from each, and which you
  would take and why, so that the user can decide without looking anything up.
- **A question carries its own context.** Right with the question, in two or three lines:
  what it is about, why it has to be decided (what was found, where the sources differ),
  and what depends on the answer. A number that points into a table further up is not
  context; the user should not have to scroll and reconstruct what is being asked.
- **The answers offered differ in substance.** Each is something that could be done or
  could be true, with what follows from it. "As shown" against "something else", or
  "agree" against "change", is not a choice. If you cannot name two answers that differ in
  substance, it is not a choice question: ask it openly, or do not ask it.
- **Put every question as a choice between named answers (A, B, C), not as yes or no.**
  "Should a member who left keep their member number? yes/no" hides what "no" means. Write the
  answers out: "A: the number stays taken for good (as it is now). B: the number can be given to
  a new member." Say which one is today's behaviour and which you would take. The user
  answers "1A, 2B", and the answer is unambiguous when read again later. A question whose
  answer is a fact (a name, a number, a date) is asked as it is.
- **Order**: first what blocks writing (the contradictions), then the rest by how much depends
  on it.
- **Not asked, registered**: what does not block writing and the user need not settle today.
  The requirement is written as the code behaves, `unreviewed`, and the point goes into the
  register as a waiting question. Say in one line how many went there and that they can be
  answered any time.
- **Not asked at all**: what the conversation or the project facts already answer (who
  decides in a project of one, for example). Take it from there.

If the user says the questions are too many or too heavy, ask fewer at a time from then on.

The list of candidates is long as well. Show it grouped by subject, and ask only for the
exceptions: "everything is as meant except ..." is a complete answer.
