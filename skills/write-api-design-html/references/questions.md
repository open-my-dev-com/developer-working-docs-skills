# What to ask

A few questions at a time. Recommend an answer where you have a reason for one, and say
the reason. What nobody can answer yet becomes a decision.

## Common rules (once)

- Under which base path do the APIs live, and how is a new version told apart?
- How are paths and items named? Is there a standard of the customer?
- How are dates, times, amounts and missing values written?
- How does a caller prove who it is? What does the token carry (the user, the roles)?
  What is returned when it is missing, and when the role is not allowed?
- Which headers does every request and every response carry? Is there an id that follows
  a request through the logs?
- What does an error body look like? Which member does the caller branch on?
- Which errors does the system handle in one place for every API (not logged in, no
  permission, an unexpected failure, a failed validation)? Which status does a failed
  validation get?
- Where do logs go and in which form? Which fields does every line carry? What does each
  level mean, and who is woken by which? What must never be logged?
- For a list: how are pages asked for and returned, and what is the largest page?

## Which APIs

- For each action of a screen that does something: does it need an API, an API that
  exists already, or none (it only moves to another screen)?
- What does the screen need when it opens?
- Is anything called by something that is not a screen (a batch, another system)?
- For each: write it now, keep it as a candidate, or no API needed (why)?

## One API

**Basics**

- What does it do, in one sentence? Which screen and action call it?
- Who may call it? May they act on every record or only on their own?
- What happens when the same request arrives twice, by a double click or a retry?
- How fast must it answer? What is the slowest case?

**Request**

- What comes in the path, what in the query, what in the body?
- For each item: type, required or not, what is accepted (length, range, allowed values,
  form), and what is done with blanks and upper and lower case?
- What does a real request look like?

**Responses**

- Which status when it worked? Is there more than one way it can have worked?
- Which items come back, and which of them are always there? Where does each value come
  from, on every way the API can succeed?
- Where a stored value and a sent value differ in type: how is one made from the other?
- What can go wrong? For each: which status and code, what does the user see (which
  message of the screen design), and can sending again help?
- Does the screen design have a message for every case the API can return?

**Flow**

- What is done first, and what next? Where can it end early, and with which answer?
- Where is a decision taken, and by which value?
- What is checked before anything is written?

**Each database access**

- Which table? By which condition are the rows picked? Are hidden or deleted rows left
  out?
- Which columns are read? For a write: which value goes into each column, and where does
  the value come from?
- What is done for no row, for one, for more than one? If more than one cannot happen:
  which constraint of the database design says so?
- Is a lock needed? What if another request changes the row in between?
- Which accesses belong to one transaction? What is undone when a later one fails?
- Does the database design have these tables and columns?

**Each external call**

- Which operation of which system, with which of our values?
- Inside or outside a transaction, and why?
- How long is waited? After which failures is it tried again, how often, how far apart?
- What happens when the same call is sent twice?
- What exactly counts as success: which status, and what must the body say? What is read
  from the answer, and what if it is missing?
- What is done for a result nobody thought of (another status, a body that cannot be
  read)? What if the call cannot even be sent?
- Which setting holds its address and which its credential, and what is the address in
  each environment?
- What is done when it fails for good: is the request failed, or does something stay
  open, and who closes it later?

**Logs**

- What will somebody want to find later? (A failed refund to send again; whether the
  provider is down; everything about one order.)
- For each: which event, written at which step, at which level, with which fields?
- Which fields have a closed set of values, and which values?
- Which values must not appear?
