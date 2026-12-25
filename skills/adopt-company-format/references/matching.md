# Step 4: match the template against what the project records

Where each place of the template comes from in the project's sources, and what is filled in after the document is handed over.

## 4. Match the template against what the project records

Go through the places of step 2 one by one and say where each comes from in the project's
source: which document, which field. Use the source and the generated document of the
skill for that kind of document as the list of what exists.

Three lists come out, and the user decides the second and third item by item:

1. **Matches**: the template asks for it and the project records it. Note every change of
   form: a list written as lines in one cell, a code shown as its label, our "in / out /
   both" written "I / O / I/O", a version n written "1.(n-1)", which picture (numbered or
   plain) at which size.
2. **The template asks, the project does not record it.** For each place: recorded from now
   on (then it is a gap in the source: add it there with its skill, or ask through
   `discuss-requirements` when nobody knows the answer; a field that only the customer's
   format needs and the skill's page has no place for is added under a name that starts
   with `_`, which the renders leave alone, so that it is not reported as a misspelled field), filled in by the customer (an
   approval, a document number), or left empty.
3. **The project records it, the template has no place.** For each: into which existing
   place and in which form, into an appendix if the customer allows one, or only in the
   project's own document.

Nothing is dropped or invented silently. A decision nobody present can make goes to the
decision register and is written into the process as open.

### What is filled in after the document is handed over

Some places are not filled when the document is written but later, by someone else: the
result, date and tester of each check in a test specification, a measured value, the
verdict and signature of an acceptance, an approval stamp. Find them in the template and
ask the user for each kind, before the process is written:

- **Where is it recorded first?** In the project's own document (the test specifications
  here take results in the browser, keep earlier runs and feed the acceptance overview),
  or in the customer's file.
- **How does it reach the other one?** Recorded here: the process says when the customer's
  file is filled from the source again (after each run, or once at the end). Recorded in
  the customer's file: the process says who reports the results back and that they are
  entered into the source with the skill of that document; until then the project's
  document and everything built on it (the overview of the acceptance test, what
  `find-dev-docs` reports as tested) shows the test as not run.
- **Or is the customer's file the only record?** Then say so in the process, and tell the
  user what the project's document no longer shows.

Two records kept by hand drift apart. Settle one as the first, in writing.
