---
description: A short memo of the customer is turned into the requirements document. The source files exist in the skill's format, the document renders (the renderer refuses an invalid source), and what the memo leaves open is reported, not filled in.
tags: [writes]
max_turns: 60
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Write the requirements document for this project from the memo below. It is all the customer has given us so far. I am Kim, the designer; the memo is from Ms. Sato of the customer's general affairs team, sent by email on 2026-12-01.

> We want staff to book meeting rooms from a web page instead of the shared spreadsheet.
> A booking is for one room, in steps of 30 minutes.
> The same room must not be booked twice for the same time.
> The person who booked can cancel until the meeting starts.
> If nobody shows up, the booking should be released automatically after a while.
