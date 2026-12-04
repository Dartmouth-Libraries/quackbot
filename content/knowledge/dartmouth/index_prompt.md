# Prompts for indexing the notebooks by disease

These prompts build `disease_index.md`, a finding aid that shows which notebooks and pages
discuss each disease. Use it to find passages when writing a context pack. The index is a
quick, rough guide made by an AI model: always check the page itself before quoting it.

## Steps

1. Open a new Claude Project or claude.ai chat.
2. Upload **one** notebook from `outputs/merged/`. **Never upload anything from `outputs/holdout/`.**
3. Copy everything inside the box under **Prompt 1** below, paste it into the chat, and send.
4. Compare the page count at the end of the answer with the **Pages** column in
   `outputs/merged/summary.md`. If it is noticeably lower, reply:
   `Continue from the page after <last page ID you listed>, same format.`
5. Copy the table and the passing-mentions list into `disease_index.md`, under a heading with the
   notebook's file name (for example `## gale.txt`).
6. Repeat steps 1–5 for each notebook. Start a new chat for each one, so earlier notebooks don't
   confuse the model.
7. When all notebooks are done, upload the filled-in `disease_index.md` to a new chat and send
   **Prompt 2**. Paste its answer at the end of `disease_index.md`, under `## A–Z index`.

## Prompt 1: index one notebook

```
The attached file is a transcription of an early-1800s medical lecture notebook. Each page
begins with a marker line like this:

===== medical-notes-ms1444-01-02-002r =====

The text after "=====" is the page ID.

Make an index of the diseases and conditions this notebook discusses. Work through the file
from the first page to the last, without skipping pages.

1. Make a markdown table with these columns:
   | Disease (as written) | Standard name | Page IDs | Covers |
   - Disease (as written): the name exactly as the notebook spells it, including old spellings
     (for example "Dispepsia", "Cholic"). If the notebook uses several names, list them all.
   - Standard name: one common name, so different notebooks can be matched up later. Use the
     usual 19th-century English term (for example "Dyspepsia", "Colic", "Phthisis"). Do not
     replace it with a modern diagnosis.
   - Page IDs: every page where the disease is discussed, copied exactly from the marker lines.
     Give a run of consecutive pages as "first to last" (for example "...-002r to ...-003v").
   - Covers: which of these the notebook includes for this disease: causes, symptoms,
     diagnosis, treatment, other.
   List the diseases in the order they first appear.
2. Only include a disease in the table if the notebook discusses it for at least a paragraph.
   Under the table, add a list called "Passing mentions": diseases named only briefly, each
   with its page IDs.
3. Only use page IDs that appear in the file. Do not guess or invent any.
4. Finish with one line: "Page markers seen: <number>. First: <page ID>. Last: <page ID>."
```

## Prompt 2: merge all notebooks into one A–Z index

```
The attached file holds disease indexes for several medical lecture notebooks, one section per
notebook. Combine them into a single markdown table sorted A–Z by standard name:

| Standard name | Also written as | Where to find it |

- Merge rows that refer to the same disease, even if their standard names differ slightly
  (for example "Colic" and "Cholic").
- "Also written as": every spelling from the "as written" column, separated by commas.
- "Where to find it": one line per notebook, as "<notebook file>: <page IDs> (<covers>)",
  separated by <br>.
- Leave out the passing mentions.
- Do not add any disease, notebook or page ID that is not in the file.
```
