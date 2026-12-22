# What to ask

A few questions at a time. Recommend an answer where you have a reason for one, and say
the reason. What nobody can answer yet becomes a decision.

## Which scenarios

Start with the user's own:

- What are you worried about once this runs?
- What went wrong in systems you ran before, and what did you wish had been written down?
- What do you already do regularly on such a system, and why?
- Who will run it, and what do they not know that you know?

Then offer what `--suggest` lists, as questions:

- This alarm exists in the environment design. What does it mean when it fires? Could it
  mean several different things?
- This backup is kept. When would it be used, and has anybody restored from it?
- These parts are in no scenario. What do users lose when one stops, is slow, or is changed
  wrongly? Is that worth writing down, or is it accepted, or does it need no scenario?

And what such systems commonly meet, each only as a question:

- a release that goes wrong; a change to the infrastructure that breaks something;
- a dependency outside the system that fails (a provider, the customer's network, a
  certificate somebody else renews);
- data that is damaged rather than lost; a deleted object; a full disk;
- a secret that leaks or expires; a person who leaves with access;
- an alert that does not reach anybody;
- things the platform does not look after by itself (versions, things that never expire,
  values put in by hand).

For each: write it now, keep it as a candidate, accept it (why, and who says so), or no
scenario needed?

## A failure or a security incident

- What exactly has gone wrong: one cause? If you would first have to find out which of
  several things it is, which are they?
- What do users or the business lose while it lasts? Which grade is that? (Ask for the
  grades first if there are none: how many, and what is lost at each.)
- How would you learn of it? Is there an alarm? If not, should there be one?
- What would you look at to be sure it is this and not something else? Which value, and
  what does it show when it is this? What does it show for the neighbouring scenarios?
- What does the platform do by itself, and how long does that take?
- What is done, step by step? After each step: which value do you look at, what must it be,
  and what do you do when it is not?
- What can the response make worse? When must it not be used?
- Who does it, with which tools and permissions, and do they have them at night?
- Who is called when it does not work? Who is told, and when?
- What is done afterwards?
- For a restore: how long may it take and how much data may be lost? Who said so? Was it
  ever tried?
- For a security incident: what is kept as evidence and where, so that the team cannot
  change it? Who must be told, within what time, and who confirms the legal time limits?

## Routine work

- What happens if it is not done? (If nobody can say, it is not a scenario.)
- Which other scenario does it prevent, let be noticed, or keep ready?
- When: how often, or on which occasion? Why that often?
- Who does it, and what can it disturb?
- What are the steps, and which value shows it was done right?

## The organisation (when the first failure is written)

- Who operates the system day to day, and who is behind each role?
- Who leads when it is serious?
- Is somebody on call at night and at weekends?
- When is an incident declared? Who is called first, who next, after how long, and how?
- Who is told at each grade, and who decides what users are told?
- When the cause is not found: after how long is who called, and who may decide to change
  something anyway?
