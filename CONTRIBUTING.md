# Contributing in your web browser

You don't need to install anything or use a terminal. Everything below happens on GitHub's website.

<!-- Organizers: add a screenshot under each step before the hackathon. -->

## Before you start

- Make sure you can sign in to GitHub and that you've been added to this repository.
  - Go to https://github.com/Dartmouth-Libraries/quackbot
- Look at `FORMATS.md` for an example of the kind of file you're making.

![](screenshots/formats-md.png)

## Add a new file

1. Open the repository on GitHub and click into the folder where your file belongs (see the table below).
2. Open the folder's template (the file whose name starts with `_`), click the copy button at the top right of the file, then go back to the folder.
3. Click **Add file** → **Create new file**.
4. Type a short file name with no spaces, ending in `.yaml` or `.md` like the template, e.g. `ms1259_007r.yaml` or `fevers.md`.
5. Paste the template and fill it in.
6. Click **Commit changes...**. Write one line saying what you added, choose **Create a new branch** and **Propose changes**.
7. On the next page click **Create pull request**. An organizer or an Apothecary will check it and merge it.

## Edit an existing file

1. Open the file and click the pencil icon.
2. Make your changes, then follow steps 6 and 7 above.

## Where your work goes

| You are... | Making... | Folder |
|---|---|---|
| Archivists | Passages | `content/knowledge/dartmouth/passages/` |
| Archivists | Context packs | `content/knowledge/dartmouth/packs/` |
| Archivists | Transcription errors | the `transcription_errors` list in each passage |
| Correspondents | Patient personae | `content/patients/` |
| Correspondents | Scenes | `content/doctors/dartmouth/scene.md`, `content/doctors/boston/scene.md` |
| Correspondents | Anachronisms | a new row in `content/anachronisms.md` |
| Board of Censors | Test cases | a new row in `evals/cases.csv` |

The Board of Censors' failure log is kept in a shared spreadsheet, not here.

## Rules that matter

- **No real health details**, yours or anyone's, in any file.
- **Nothing from the held-out half of the corpus** goes into this repository.
- Copy doses and remedies **exactly as written**. Mark words you can't read as `[illegible]`.
- No new curated personae for Indigenous, enslaved, or servant patients until after the group's consultation with advisors.
- In Markdown files, text between `<!--` and `-->` is a note for the group; the doctor never sees it.

If something goes wrong, don't worry: nothing you do in a pull request changes the doctor until it is merged.
