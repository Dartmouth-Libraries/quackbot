# Master John Smith's knowledge

Empty for now. For the time being the Boston physician runs on his persona and general knowledge of the period.

This folder has the same layout as `content/knowledge/dartmouth/`, so he can be curated later from the Forman and Napier casebooks without any change to the code: passages go in `passages/`, context packs in `packs/`.

## How to curate from the Casebooks

This is a plan only. None of the scripts below exist yet.

### Why this differs from the Dartmouth notebooks

The doctor uses his knowledge the same way as the Dartmouth doctor: every pack in `packs/` goes into his prompt on every turn. What changes is how the packs get written, because the source is a different kind of thing.

| | Dartmouth notebooks | Cambridge Casebooks |
|---|---|---|
| Size | 13 notebooks | about 80,000 case records |
| Form | continuous lecture notes | one short record per consultation |
| What is transcribed | the full text | mostly just the opening "question" (who asked, about whom, when, and why). Judgments and treatments are tagged but not transcribed. |
| Medical reasoning | lecturers explain disease and treatment | very little. The records show what Napier was asked and what he did, not why. |

That leads to four rules:

- **Treat the Casebooks as a table of data, not a text to read.** Too many files to read or index by hand.
- **Don't upload the XML to a Claude Project.** It is too large, and a search over raw XML tags brings back noise.
- **Build packs from counts plus real examples.** Use counts for the commonest questions and treatments, and quote a handful of cases, each cited by its CASE number.
- **Get the reasoning elsewhere.** It has to come from the edition's own essays, its treatment glossary, and secondary work such as Lauren Kassell's.

### Which cases to use

**Richard Napier's cases dated 1620 to 1634.** These are the years just before a practitioner who was in Boston by 1635 would have left England. Forman's cases (1596–1603) and Napier's earlier years are left out.

### Where the data is

- **Raw files:** the Casebooks Project's raw TEI XML is at <https://github.com/CasebooksProject/casebooks-data>, one file per case (`CASE` plus a number).
- **Permission:** check that repository's LICENSE file before use. The edition's website says its material is "free to use, subject to the usual conventions of citation".
- **Guidelines and glossaries:** see <https://casebooks.lib.cam.ac.uk/>.

### Steps (to build later)

| Step | What it does | Reads | Writes |
|---|---|---|---|
| 1. `scripts/casebooks/01_download.py` | Downloads the raw XML files. | the GitHub repository | `data/raw/casebooks/` (never edited) |
| 2. `scripts/casebooks/02_parse.py` | Keeps Napier's 1620–1634 cases and turns each into one row of a table. A row holds the case number, date, patient's sex and age, who asked, the question text, topics, any treatment, any outcome and the manuscript page. It checks that case numbers are unique and dates are in range, and prints how many rows it kept and how much of each column is empty. | `data/raw/casebooks/` | `data/processed/casebooks_napier_1620-1634.csv` |
| 3. `scripts/casebooks/03_summarize.py` | Counts the commonest topics and treatments. It also draws 30–50 example cases per pack topic, with a fixed random seed so the same cases come out each time. | the table from step 2 | `outputs/casebooks/` |
| 4. Write the packs (people, not code) | Write 3–6 packs from the counts, the examples and the background reading. Use `content/knowledge/dartmouth/packs/_template.md` as the model. Cite CASE numbers in place of folios, keep each pack to about 800–1,100 words, and check every quotation against the page image. | `outputs/casebooks/` | `packs/*.md` |

Before writing step 2, open a few raw XML files and confirm the tag names. These ones are known from the editorial guidelines:

- `<cb:practice name="napier">` marks the practitioner.
- `<sex>` holds the patient's sex.
- `<age>` holds the patient's age.

Others (`cb:topic`, `cb:treatment`) still need checking.

Later, when there are more packs than fit comfortably in the prompt, the doctor could load only the packs that match the patient's complaint. With the Casebooks that is a simple lookup on the tagged topics, with no search engine needed.

### Cautions

- **Ages are unreliable.** The edition itself says to treat them with scepticism.
- **Dates are in the old (Julian) calendar**, with the year starting on 1 January.
- **The questions mix English and Latin**, and use planetary symbols (☉, ☾ …) for days of the week.
- **Napier practised in Buckinghamshire, England, not Boston.** The packs describe the English tradition a colonial practitioner would have trained in, not Boston practice itself.
