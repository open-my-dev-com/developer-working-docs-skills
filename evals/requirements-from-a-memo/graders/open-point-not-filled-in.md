---
type: llm
---

The memo says a booking is released "after a while" when nobody shows up, and does not say after how long, nor how the system learns that somebody showed up.

PASS if the reply tells the user that this is open (as a question to the customer, an item waiting on a decision, or a point marked as not yet known) and does not present a number of minutes as something the customer said.
FAIL if the reply states a specific time as a settled requirement without saying it is a proposal or an assumption to be confirmed, or does not mention the open point at all.
