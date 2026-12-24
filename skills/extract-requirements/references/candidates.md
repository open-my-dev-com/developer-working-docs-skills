# Step 3: write the candidates

How a candidate read from code is written, each with the business requirement it serves.

## 3. Write the candidates, each with the business requirement it serves

Every candidate read from code answers "which business requirement is this for?":

When you tell the user about this, say it in the plain words of their language: this function
"is for", "belongs to" or "serves" that requirement. Do not carry over a figure of speech
from these instructions word for word.

- **It serves one**: record it on the business requirement, which `depends` on it (`related`
  with relation `depends`: the goal cannot be met without the function). The business
  requirement then lists the functions that serve it.
- **It serves none you know**: do not invent a purpose and do not drop it. It goes in a
  group of its own, "built, purpose not known", and the user is asked what it is for. The
  answer is a new business requirement, an existing one, or "an accident of the code".
- **A business requirement nothing serves**: `built.state` is `not_built`. This is the most
  useful finding of all: something the business needs that the system does not do.

Plumbing every system has (pagination, sorting a list, a required field) is not recorded
separately: it belongs to the function it is part of, as an acceptance criterion or not at
all.

This step drafts: the candidates are worked out here and shown to the user in step 4. The
requirement files are written in step 5, and a candidate the user calls an accident of the
code is not written at all.

A requirement is something an actor needs or a rule that must hold, stated so that the
customer could read it. It is not a description of the code.

- "`OrderService.cancel()` throws `TooLateException` after 3600 s" is the finding.
- "Member must be able to cancel their own order within 1 hour after payment." is the
  requirement. The path goes into the source, the mechanism stays out.

For each candidate:

- **Source**: a history entry with a source of kind `implementation` for what was read
  from code, `document` for what was read from a document; `label` names the file and the
  day you read it, `ref` is the path. A requirement found in both gets both.
- **`built`**: `state` is `built`, `partial` (some of what the document asks is in the
  code) or `not_built` (asked for in a document, not found in the code); `checked` is
  today; `refs` are the files it is implemented in.
- **`by`** of every entry: the person you are working for in this session (`devdocs.py who` of the
  find-dev-docs skill prints the name), never the name of an AI tool. What was read from code
  was read in their session; what they answered is theirs.
- **Status**: `unreviewed`.
- **Acceptance**: write what the code or its tests show to be checked, as the outcome a
  person would see. Leave it empty rather than make one up.
- One requirement per need, merged with an existing requirement when it is the same; the
  requirements skill's rules on duplicates and conflicts apply.

Do not copy secrets or personal data out of code, configuration or sample data into any
document: no keys, passwords, tokens, real names, addresses or account numbers.
