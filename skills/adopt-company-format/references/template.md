# Steps 2 and 3: read the template, and make sure the file can be written here

How a template is read down to its exact places, and how to find out with which tools its file type can be written in this environment.

## 2. Read the template, place by place

The process has to name exact places, so read the template down to them. For Excel and
Word files this lists what is where:

```bash
python3 <skill-dir>/scripts/formats.py read <template.xlsx | template.docx> [--out FILE]
```

For a workbook it gives, per sheet, every text with its cell or merged range, the empty
formatted boxes, the rows of empty formatted cells that form a table waiting to be filled,
formulas, cells with a choice list, and where pictures and shapes sit. For a Word file it
gives the paragraphs with their styles and every table with its rows. It only reads. For
any other type, read it with a tool of this environment that can open it, or ask the user
for the file saved as .xlsx or .docx, a PDF, or pictures of each page. Do not describe a
template you have not seen.

Then look at the template as a person would (and at the finished sample, if there is one)
and take down, **for every place that is filled in**:

| File type | A place is named by |
|---|---|
| Excel | Sheet and cell or range (`Cover` D11:F11). For a table: the header row, the first data row, the prepared rows, and each column |
| Word | Chapter (its heading number and text), then the paragraph under it, or the table with its row and column |
| Other | Whatever names one spot without doubt in that format: page and field name, slide and placeholder |

and for each place: what the box is called, what it asks for, and how it is written in the
finished sample (sentence endings, terms, how much detail, what is left empty). Note also
what the template fixes about form: the unit of a file, file names, numbering, the cover,
the revision history, page set-up.

Where the template does not show what a box is for, ask. A guess here is repeated in every
document written afterwards.

## 3. Make sure the file can be written here

The point of the process is that the AI writes the customer's document. Find out with
which tool that works in this environment; do not assume from the file type.

1. **What can write this file here?** Name the tools actually present (a document skill or
   connector, the application itself, a library).
2. **Does a written copy keep the template?** Make a copy, write one harmless value with
   the tool, and have the user open the copy in the real application. Merged cells, shapes,
   pictures, headers and footers, print areas, macros and protection are what breaks. Some
   libraries keep cell values and silently drop shapes and pictures when they save a file
   they opened; that cannot be seen without opening the result. Try the next tool when one
   fails.
3. **If nothing here writes it safely, what would?** An add-in, a connector, a permission,
   a different file version, the template unprotected. Say exactly what is needed and who
   has to arrange it, and wait for it: the process is finished once the file can be
   written.

If it cannot be made possible at all, say so plainly. Then the customer either accepts the
project's own format (record who agreed, in the decision register too) or the format is
not adopted; a process in which people copy the content over by hand is not what this
skill is for.

What stays with people is only what is theirs by nature: a signature, an approval, a number
their system gives out.
