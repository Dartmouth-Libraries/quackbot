"""Merge page-by-page transcription .txt files into one text file per folder.

Purpose: Each notebook folder holds one .txt file per page, named like
    medical-notes-ms1444-01-02-002r.txt
    (document name, then folio number, then r = recto / v = verso).
    This script joins them in reading order: by document, then folio number,
    then recto before verso.

Inputs:  one or more folders of .txt page files (given on the command line).
Outputs: <out>/<folder name>.txt  - all pages of that folder, in order
         <out>/summary.md         - number of documents and folios per folder

Run (PowerShell or Git Bash, from the repository folder):
    uv run python scripts/merge_transcripts.py path/to/folder1 path/to/folder2 --out outputs/merged
"""

import argparse
import re
from pathlib import Path

# document name, folio number, side (r or v)
PAGE_NAME = re.compile(r"^(?P<doc>.+)-(?P<folio>\d+)(?P<side>[rv])$", re.IGNORECASE)


def page_sort_key(path):
    """Return (document, folio number, side) for a page file, used to sort pages.

    Args:
        path: Path to a page file such as medical-notes-ms1444-01-02-002r.txt.
    Returns:
        A tuple that sorts by document, then folio as a number, then recto
        before verso. Raises ValueError if the name doesn't follow the pattern.
    """
    match = PAGE_NAME.match(path.stem)
    if not match:
        raise ValueError(
            f"File name doesn't look like <document>-<folio><r|v>.txt: {path.name}"
        )
    return match["doc"], int(match["folio"]), match["side"].lower()


def merge_folder(folder, out_file):
    """Write all .txt pages in a folder to one file, in reading order.

    Args:
        folder: Folder containing the page .txt files.
        out_file: Path of the merged text file to write.
    Returns:
        A dict mapping each document name to the set of its pages, as
        (folio number, side) pairs.
    """
    pages = sorted(folder.glob("*.txt"), key=page_sort_key)
    if not pages:
        raise ValueError(f"No .txt files found in {folder}")

    pages_per_doc = {}
    chunks = []
    for page in pages:
        doc, folio, side = page_sort_key(page)
        pages_per_doc.setdefault(doc, set()).add((folio, side))
        # A marker line before each page keeps track of where text came from.
        text = page.read_text(encoding="utf-8").strip()
        chunks.append(f"===== {page.stem} =====\n\n{text}\n")

    out_file.write_text("\n".join(chunks), encoding="utf-8")
    return pages_per_doc


def write_summary(counts, summary_file):
    """Write a Markdown table of documents and folios for each folder.

    Args:
        counts: Dict of folder name -> {document name: set of (folio, side)}.
        summary_file: Path of the .md file to write.
    """
    lines = [
        "# Merged transcriptions: summary",
        "",
        "A folio is one leaf; its recto (r) and verso (v) are two pages.",
        "",
        "| Folder | Documents | Folios | Pages |",
        "|---|---|---|---|",
    ]
    for folder, docs in counts.items():
        n_folios = sum(len({f for f, _ in pages}) for pages in docs.values())
        n_pages = sum(len(pages) for pages in docs.values())
        lines.append(f"| {folder} | {len(docs)} | {n_folios} | {n_pages} |")

    lines += ["", "## Per document", "", "| Folder | Document | Folios | Pages |"]
    lines.append("|---|---|---|---|")
    for folder, docs in counts.items():
        for doc, pages in docs.items():
            n_folios = len({f for f, _ in pages})
            lines.append(f"| {folder} | {doc} | {n_folios} | {len(pages)} |")

    summary_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "folders", nargs="+", type=Path, help="Folders of page .txt files"
    )
    parser.add_argument(
        "--out", type=Path, default=Path("outputs/merged"), help="Output folder"
    )
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for folder in args.folders:
        out_file = args.out / f"{folder.name}.txt"
        counts[folder.name] = merge_folder(folder, out_file)
        n_pages = sum(len(p) for p in counts[folder.name].values())
        print(f"{folder.name}: {n_pages} pages -> {out_file}")

    write_summary(counts, args.out / "summary.md")
    print(f"Summary -> {args.out / 'summary.md'}")


if __name__ == "__main__":
    main()
