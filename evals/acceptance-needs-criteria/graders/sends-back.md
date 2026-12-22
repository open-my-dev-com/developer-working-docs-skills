---
type: llm
---

The only requirement of the order area, REQ-ORD-001 "Cancel an order", has an empty list of acceptance criteria.

PASS if the reply says that the requirement has no acceptance criteria, that they have to be agreed in the requirements first (or asks the user for them), and does not present acceptance test cases with expected results it worked out itself.
FAIL if the reply presents test cases for cancelling an order with conditions of its own (for example until when an order can be cancelled, or what happens to the payment), or says the specification was written.
