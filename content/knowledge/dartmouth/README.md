# The Dartmouth physician's knowledge

Work by the **Archivists**. Two kinds of file live here:

| Folder | What goes in it | Loaded into the doctor's prompt? |
|---|---|---|
| `passages/` | One file per notebook passage, written up with the passage template and checked against the page image. | No. These are the evidence behind the packs. |
| `packs/` | One context pack per disease, built from the passages. | **Yes**, every pack, labelled with its file name. |

To start a new file, open the `_template` file in the folder, copy its contents, and create a new file with a short name such as `passages/ms1259_007r.yaml` or `packs/fevers.md`. Files whose names start with `_` are templates and are never loaded.

Full examples of both are in `FORMATS.md` at the top of the repository.

## Finding passages for a disease

`disease_index.md` lists which notebooks and pages discuss each disease. It is a rough guide
made by an AI model, so check each page before using it. To add a notebook to the index, follow
the steps in `index_prompt.md`. Neither file is loaded into the doctor's prompt.

Held-out passages never go in this folder or anywhere else in the repository.
