# Language

The language of names, definitions and reasons. Read it before you write any text of the design.

## Language

Write names, definitions and reasons in the language of the requirements. Set `lang` in
`project.json`; labels exist for `en`, `ko` and `ja`. For another language, give every label
in a `labels` object in `project.json`, using `labels/en.json` as the list of keys. Keys,
table names and column names stay in ASCII.

One document, one language. Everything a person reads is in the language of
`project.json` (`lang`); ids, keys, codes, names of products and technologies, and names
in code or in the database stay as they are. Material in another language is taken over in
the document's language, not pasted.

The renderer warns about text that is probably in another language (letters of another
script, a sentence with no letter of the document's language). It cannot judge wording. A name that stays as it is written (a product, a brand, a term of the customer) is listed under `keep_as_written` in `project.json`, and the warning leaves it alone.
So after writing or changing the document, read the rendered result once only for
language, apart from checking the content: mixed languages, a term written two ways, a
sentence translated word for word. Where the tool can start a separate agent, give this
reading to one that did not write the document, with the rendered Markdown and the
language; correct what it reports in the source and render again. In Claude Code the
plugin brings this reader as the agent `dev-docs:language-reviewer`.
