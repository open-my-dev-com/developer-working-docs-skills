# Language

Which language the screens are written in, and what stays as it is. Read it before you write any text of a screen.

## Language

Write the screens in the language of the product's users and of the project's other
documents. Labels of the document exist for English, Korean and Japanese.

One document, one language. A design in which some sentences are in another language reads
as unfinished, and the reader cannot tell which wording is meant to appear on the screen.
Everything a person reads is in the language of `project.json` (`lang`): names, labels,
messages, rules, conditions, history, samples. What stays as it is: ids, keys, codes, field
names of an API, table and column names, and words the product itself shows in another
language. Material in another language (requirements, an API design, a customer's file) is
taken over in the document's language, not pasted.

The renderer warns about text that is probably in another language: Korean or Japanese
letters in an English document, Japanese letters in a Korean one, a sentence with no letter
of the document's language. It cannot judge wording. A name that stays as it is written (a product, a brand, a term of the customer) is listed under `keep_as_written` in `project.json`, and the warning leaves it alone. So after writing or changing a
document, read the rendered result once only for language, apart from checking the
content: mixed languages, a term written two ways, a sentence translated word for word,
labels that differ from the words of the product. Where the tool can start a separate
agent, give this reading to one that did not write the document, with the rendered
Markdown and the language; correct what it reports in the source and render again. In Claude Code the
plugin brings this reader as the agent `dev-docs:language-reviewer`.

Before the user confirms a design, have it read by someone who has to build from it and
did not write it: what blocks them, what they would have to guess, where two documents
disagree. In Claude Code the plugin brings this reader as the agent
`dev-docs:build-reviewer`; elsewhere start a separate agent with that task. Settle what it
reports with the user before the status becomes `confirmed`.
