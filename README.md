# Dr. Quackbot

A historical roleplay chatbot built by the **Text Analysis in a World of AI (TAWAI)** working group, Research Facilitation, Dartmouth Libraries.

Users play patients and consult two period doctors, who diagnose and "treat" them using obsolete medical knowledge:

- **The Dartmouth physician, about 1820.** His knowledge comes from early-1800s medical lecture notebooks held at Rauner Special Collections.
- **Master John Smith, a physic and astrology practitioner in early Boston.** He gives second opinions in the manner of Simon Forman and Richard Napier.

It is for education and entertainment only, never real medical advice. **For now the doctors stay inside the working group: please don't share links or demos outside it.**

## 1. What is in this repository

| Folder or file | What it holds | Who edits it |
|---|---|---|
| `content/doctors/` | Each doctor's instructions (`persona.md`) and setting (`scene.md`) | Correspondents, organizers |
| `content/knowledge/` | Notebook passages and the context packs built from them | Archivists |
| `content/patients/` | Patient personae, plus historical sketches to draw on | Correspondents |
| `content/anachronisms.md` | Modern words and how each doctor should react | Correspondents |
| `evals/cases.csv` | Test cases for the evaluation after the hackathon | Board of Censors |
| `src/quackbot/` | The small program that puts it all together | Apothecaries |
| `runs/` | Transcripts and prompts saved on your own computer (not uploaded) | Nobody, it fills itself |
| `FORMATS.md` | One complete example of every kind of file | Apothecaries keep it current |
| `CONTRIBUTING.md` | How to add or edit files in the browser, no programming needed | |

The held-out half of the notebook corpus is **not** in this repository. It lives on the shared drive, so it can never end up in a doctor's prompt or a Claude Project.

**Most people never need anything below this line.** You can contribute entirely in your web browser; see `CONTRIBUTING.md`.

## 2. One-time setup (for running the doctor on your own computer)

1. Install **uv**, which installs Python and everything else this project needs. Follow Research Facilitation's guide at [dartgo.org/python-setup-uv](https://dartgo.org/python-setup-uv).
2. Download this repository (in VS Code: *Clone Git Repository*), and open a terminal in its folder.
3. Install the project's packages (PowerShell or Git Bash):
   ```
   uv sync
   ```
4. Copy `.env.example` to a new file called `.env`, and fill in your Dartmouth Chat API key and the model name. `.env` is never uploaded.

## 3. How to run it

All commands work in PowerShell or Git Bash, from the repository folder.

**Save a doctor's assembled instructions, to paste into a Claude Project.** This needs no API key, and works even when chat.dartmouth.edu is down:
```
uv run quackbot prompt dartmouth
```

**Hold a consultation in the terminal** (needs `.env` set up and chat.dartmouth.edu working):
```
uv run quackbot chat dartmouth
```

Options for both commands:

| Option | What it does |
|---|---|
| `boston` instead of `dartmouth` | Consult Master John Smith instead |
| `--no-knowledge` | Leave out the group's context packs, to compare the doctor with and without them |
| `--patient example_farmer` | Start from a patient file in `content/patients/`. The doctor is told the patient's name, age and station; the opening line is sent for you. |

Type `quit` to end a consultation. Consultations stop after 20 patient messages.

## 4. What each command reads and writes

| Command | Reads | Writes |
|---|---|---|
| `quackbot prompt` | `content/doctors/<doctor>/`, `content/knowledge/<doctor>/packs/`, and the patient file if given | `runs/<date>_prompt_<doctor>_....md`: the assembled instructions |
| `quackbot chat` | The same, plus `.env` | `runs/<date>_chat_<doctor>_....md`: the run details, the conversation, and the exact prompt used, saved after every message |

Both print the approximate size of the assembled prompt in tokens. Instructions are assembled in this order: persona, scene, context packs (each labelled with its file), patient.

## 5. If chat.dartmouth.edu is down

The campus service has had outages. Everything except `quackbot chat` still works. Run `quackbot prompt`, paste the file's contents into a Claude Project's instructions, and hold the consultation there. To compare with and without the group's knowledge, make one Project from each version.

## 6. Merging page transcriptions into one file

Notebook transcriptions come as one `.txt` file per page, named `<document>-<folio><r|v>.txt` (for example `medical-notes-ms1444-01-02-002r.txt`). To join each folder's pages into a single text file (PowerShell or Git Bash):
```
uv run python scripts/merge_transcripts.py path/to/folder1 path/to/folder2 --out outputs/merged
```

By default each merged file is named after the notebook's folder. Generic folder names (`searchable_transcript_pages`, `plaintext`) are skipped, so `.../batcheller/plaintext/searchable_transcript_pages` becomes `batcheller.txt`. The list of generic names is at the top of the script. To choose the names yourself, add `--name` with one name per folder, in the same order as the folders (`.txt` is added if you leave it off):
```
uv run python scripts/merge_transcripts.py path/to/folder1 path/to/folder2 --name ms1444_vol1 ms1444_vol2
```

Pages are put in reading order: by document, then folio number, then recto before verso. Some notebooks name pages differently, and these are handled too: pages with no r/v (`002`), files covering two pages (`034v-035r`), inserted slips (`055v-01`, placed right after `055v`), and additional leaves (`add-001r`, placed after the main pages). The full list is in the comments at the top of the script. Each page starts with a marker line such as `===== medical-notes-ms1444-01-02-002r =====`. The script stops with an error if a `.txt` file in a folder doesn't follow the naming pattern, or if two folders would be saved under the same name.

| Reads | Writes |
|---|---|
| Every `.txt` file in each folder given | `outputs/merged/<name>.txt`: that folder's pages, in order |
| | `outputs/merged/summary.md`: number of documents, folios and pages for each name. Folios shows n/a when page names don't give r or v. |

## 7. Readable versions of the Casebooks master lists

The Casebooks Project (Forman and Napier, 1596–1634) keeps its reference lists (topics, kinds of consultation, occupations, relationships, people) as XML in the `master-lists` folder of its data download. This step turns them into pages anyone can read, styled like an old printed book. Each page has a search box, works offline in any browser, and can be printed or saved as PDF. Short notes headed *Editor's note* are the Casebooks editors' instructions to their own transcribers, shown in smaller type. The 61,000 named people are too many for a page, so they go into a table instead.

To build them (PowerShell or Git Bash):
```
uv run python scripts/casebooks/05_master_lists.py "path/to/casebooks-data-master/master-lists"
```

Then open `outputs/casebooks/master-lists/index.html` in a browser. To share them, send the whole folder.

| Reads | Writes (in `outputs/casebooks/master-lists/`) |
|---|---|
| `topics.xml` | `topics.html`: 452 topics, i.e. what people consulted about |
| `consultation-types.xml` | `consultation-types.html`: 89 kinds of entry (horary, decumbiture, ...) |
| `occupations.xml` | `occupations.html`: 315 occupations, A to Z |
| `relations.xml` | `relations.html`: 232 relationships (wife, servant, master ...) |
| `names-hands.xml`, `names-org.xml`, `names-personGrp.xml` | `people-of-note.html`: the 44 writers ("hands"), 99 organizations and ships, 180 groups |
| `names-forman-only.xml`, `names-napier-only.xml`, `names-both-forman-napier.xml` | `names.csv`: one row per person (61,231). About 7,900 have no recorded name, only a sex and a case. |
| `languages.xml` | listed on `index.html` |

The script prints how many entries each page has, and warns if a count doesn't match the XML. Any case number can be looked up at `https://casebooks.lib.cam.ac.uk/cases/CASE<number>`. The data is licensed CC BY-NC-SA 4.0. Each page credits the Casebooks Project.
