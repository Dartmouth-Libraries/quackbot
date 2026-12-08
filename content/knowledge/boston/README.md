# Master John Smith's knowledge

Empty for now. For the time being the Boston physician runs on his persona and general knowledge of the period.

This folder has the same layout as `content/knowledge/dartmouth/`, so he can be curated later from the Forman and Napier casebooks without any change to the code: passages go in `passages/`, context packs in `packs/`.

## How to curate from the Casebooks

Steps 1–4 are built. Writing the packs is still to do: start with `outputs/casebooks/themes_summary.csv` and the theme files.

### Two kinds of source, two jobs

The doctor uses his knowledge the same way as the Dartmouth doctor: every pack in `packs/` goes into his prompt on every turn. What differs is the source, which comes in two parts.

| | Fully transcribed cases (blog) | All cases (XML) |
|---|---|---|
| How many | 430 cases (Napier 391, Forman 39), 1597–1635 | about 80,000; we use Napier's 30,092 from 1620–1634 |
| What they hold | the whole entry in modern spelling: the complaint in the patient's words, notes beside the chart, Napier's or Forman's judgment, and sometimes the treatment | only the opening line (name, place, age, date, hour), the edition's topic, and yes/no flags for judgment and treatment |
| Job for the doctor | **what he says and how he reasons.** These are the passages and the quoted examples in the packs, the way the lecture notes are for Dartmouth. | **what is typical.** Who came, how often and about what, so the doctor and the test patients stay realistic. |

How to use them:

- **The packs' content comes from the full cases**, Forman's and Napier's from every year. There are too few to filter by date, and the persona says he trained under Forman. Each pack says who wrote a case and when.
- **The large table decides which packs to write first and how to weight them.** Its topic counts show what patients actually brought (see "What step 1 found"). It can also feed one short "practice in numbers" pack (most patients came for themselves, urine was often sent, and so on), and its names, villages, ages and complaints are good starting points for test patients in `content/patients/` and `evals/cases.csv`.
- **Don't upload the raw files to a Claude Project.** The XML is too large, and searching raw XML tags brings back noise.
- **Some reasoning still has to come from elsewhere.** The blog leaves treatment out in 179 of the 430 cases ("[Lengthy treatment.]"), and astrology is often only summarised. The edition's essays, its treatment glossary and secondary work such as Lauren Kassell's can fill the gaps.

### Where the data is

All Casebooks files stay in the project's shared Dropbox, in `Quackbot/processed/cambridge_quack_casebooks_1600s/`. They are never copied into this repository, so they don't take up space on GitHub. Don't edit them.

- **`cases/`**: one XML file per case, named `CASE` plus a number. Downloaded from the Casebooks Project's raw data at <https://github.com/CasebooksProject/casebooks-data>.
- **`full_cases/`**: one file per blog post (e.g. `case-78483.json`), saved by step 2 from <https://casebooks.wordpress.com/>, where the cases are also grouped by theme.
- **Permission and citation:** check the data repository's LICENSE file before sharing anything built from it. The edition's website says its material is "free to use, subject to the usual conventions of citation". Cite each case by its number and the Casebooks Project (Lauren Kassell et al., eds., *The casebooks of Simon Forman and Richard Napier, 1596–1634: a digital edition*).
- **Guidelines and glossaries:** see <https://casebooks.lib.cam.ac.uk/>.

### Steps

Run each step from the repository folder (PowerShell or Git Bash), with the paths to your own copy of the Dropbox folder.

| Step | What it does | Reads | Writes |
|---|---|---|---|
| 1. `scripts/casebooks/01_parse.py` | Keeps Napier's 1620–1634 cases and turns each into one row of a table: case number, date, who asked and who the question was about (name, sex, age, occupation), the edition's topics, whether a judgment, treatment or recipe is recorded, other notes (such as urine sent), notes beside the chart, and the question text in modernised spelling. Checks that case numbers are unique and dates are in range, and prints how much of each column is empty. About two minutes. | `cases/` | `data/processed/casebooks_napier_1620-1634.csv` |
| 2. `scripts/casebooks/02_download_full_cases.py` | Saves every post from the Casebooks blog, using WordPress.com's public posts API. Skips posts already saved, so it can be re-run to pick up new ones. | the blog | `full_cases/` in Dropbox |
| 3. `scripts/casebooks/03_extract_full_cases.py` | Takes the plain text of each post and adds the case's facts from its XML (practitioner, date, manuscript, patient, topics, chart notes). Joins cases the blog posted twice, and flags cases where the blog left the treatment out. | `full_cases/` and `cases/` | `data/processed/casebooks_full_cases.csv` |
| 4. `scripts/casebooks/04_summarize.py` | Writes reading material for pack writers (listed below). Takes a few seconds. | both tables | `outputs/casebooks/` |
| 5. Write the packs (people, not code) | Write packs following the blog's themes, the commonest first. Use `content/knowledge/dartmouth/packs/_template.md` as the model. Cite CASE numbers in place of folios, keep each pack to about 800–1,100 words, and check every quotation against the page image. | step 4's outputs | `packs/*.md` |

```
uv run python scripts/casebooks/01_parse.py "path/to/cambridge_quack_casebooks_1600s/cases"
uv run python scripts/casebooks/02_download_full_cases.py "path/to/cambridge_quack_casebooks_1600s/full_cases"
uv run python scripts/casebooks/03_extract_full_cases.py "path/to/cambridge_quack_casebooks_1600s/full_cases" "path/to/cambridge_quack_casebooks_1600s/cases"
uv run python scripts/casebooks/04_summarize.py
```

What step 4 writes, in `outputs/casebooks/`:

| File | What it is | Use it for |
|---|---|---|
| `themes/<theme>.md` | Every full case in one blog theme, oldest first, with its source, patient, topics and an edition link | Reading and quoting when writing that theme's pack |
| `themes_summary.csv` | One row per theme: number of cases, how many by Napier and Forman, how many dated 1620–1634, how many with the treatment left out, the commonest edition topics, and how many of Napier's 1620–1634 cases share the top topic | Choosing which packs to write first |
| `topic_counts.csv` | Every edition topic, with its count in Napier's 1620–1634 table and among the full cases | Seeing what was common and what the blog under- or over-represents |
| `practice_in_numbers.md` | Who came to Napier in 1620–1634 and how (sex, age, who asked, urine, kinds of consultation, commonest topics) | A "practice in numbers" pack, and checking the doctor's claims |
| `sample_cases.csv` | 20 random cases for each of the 15 commonest specific topics (300 in all), with a fixed seed | Building test patients |

The code that reads a case's XML file is shared by steps 1 and 3, in `src/quackbot/casebooks.py`.

### What step 1 found (8 December 2026)

- **How many cases:** 30,092 of Napier's cases are dated 1620–1634. Another 988 of his cases have no date at all and are left out. The table is about 7 MB.
- **Fewer cases in 1634:** only 522, compared with about 2,000–2,600 in each earlier year, because Napier died in April 1634.
- **Topics are mostly vague.** 73% of cases have only the topic "unspecifiedMedical". The next commonest are unspecified passions of the mind (6%), witchcraft suffered (3%), suspected witchcraft (2%) and pregnancy (1.5%).
- **The question text is usually short.** It typically gives only a name, place, age, date and hour (for example: "An Smyth of Shenlye 41 y Decemb 17 Friday h. 4. 20 p m 1624"). Spelling of names is left as written.
- **Judgments and treatments are only yes/no flags.** 84% of cases record a judgment and 74% a treatment, but their content isn't transcribed. 2% say the treatment was a sigil (an astrological charm).
- **Chart notes are rare but useful.** 2% of cases have words beside the chart, often naming the illness (CASE78483: "Cataract feared").
- **Patients mostly came for themselves:** in 86% of cases the person asking was the patient. Occupations are given in only 6% of cases.

### What step 3 found (8 December 2026)

- **430 fully transcribed cases** from 435 blog posts. Eight cases were posted twice under different themes and are joined; one post holds two cases; one post is a note, not a case, and is left out. Every case matched an XML file.
- **Mostly Napier:** 391 Napier, 39 Forman. By decade: 1590s 58, 1600s 135, 1610s 106, 1620s 80, 1630s 47, undated 4. 124 are dated 1620–1634.
- **Short:** a median of 88 words per case, the longest 531.
- **Treatment often missing:** the blog left the treatment out of 179 cases.
- **Themes with the most cases:** chastity diseases (42), pregnancy and fertility (37), witchcraft (31), mind and gut (27), angels (26), frenzy (25), childbirth (21), love (20), venereal disease (20), devil, haunted or possessed (20).

### What step 4 found (8 December 2026)

- **Napier's patients, 1620–1634:** 54% women and 44% men. The median recorded age is 31, and most patients were in their 20s (26%) or 30s (20%). Urine is mentioned in 31% of cases, and 96% of consultations were horary (a chart cast for the hour of the question).
- **The themes with the most full cases are mostly Napier's:** all 44 "chastity diseases" cases, 30 of 31 witchcraft cases, and all 25 frenzy cases. Forman's cases cluster in "pregnancy and fertility" (17 of 37) and "can beget no child" (6 of 8).
- **Some themes have no cases from 1620–1634:** angels and frenzy, for example. A pack on those would draw only on earlier years.
- **The "how common" column is a rough guide.** It counts Napier's 1620–1634 cases sharing a theme's top edition topic. Several themes share the broad topic "unspecifiedPassions" (troubled mind), so they show the same number.

Later, when there are more packs than fit comfortably in the prompt, the doctor could load only the packs that match the patient's complaint. With the Casebooks that is a simple lookup on the tagged topics or blog themes, with no search engine needed.

### Cautions

- **Ages are unreliable.** The edition itself says to treat them with scepticism.
- **Dates are in the old (Julian) calendar**, with the year starting on 1 January.
- **The XML questions mix English and Latin**, and use planetary symbols (☉, ☾ …) for days of the week. The blog translates the Latin in square brackets.
- **The blog's themes over-represent the unusual.** It picked striking cases (witchcraft, angels, frenzy), so use the large table, not the blog, for what was common.
- **Napier practised in Buckinghamshire, England, not Boston.** The packs describe the English tradition a colonial practitioner would have trained in, not Boston practice itself.
