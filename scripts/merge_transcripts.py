r"""Merge page-by-page transcription .txt files into one text file per folder.

Purpose: Each notebook folder holds one .txt file per page, named like
    medical-notes-ms1444-01-02-002r.txt
    (document name, then folio number, then r = recto / v = verso).
    This script joins them in reading order: by document, then folio number,
    then recto before verso. Other naming patterns are listed at PAGE_NAME.

Inputs:  one or more folders of .txt page files (given on the command line).
Outputs: <out>/<name>.txt  - all pages of that folder, in order. The name is
                             set with --name, or defaults to the notebook's
                             folder (see GENERIC_FOLDER_NAMES below).
         <out>/summary.md  - number of documents, folios and pages per name

Run (PowerShell or Git Bash, from the repository folder):
    uv run python scripts/merge_transcripts.py path/to/folder1 path/to/folder2 --out outputs/merged

Sample CLI instructions:

uv run python scripts/merge_transcripts.py \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\batcheller\plaintext\searchable_transcript_pages" \
        --out outputs/merged 

uv run python scripts/merge_transcripts.py \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\chadbourne\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\chadbourne-2\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\eaton_arteries\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\eaton_on-diseases\plaintext\verbatim_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\eaton-2\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\eaton-4\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\eaton-5\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\elder_003294\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\emmons-2\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\gale\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\gale-2\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\gale-3\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\gale-4\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\j-s-goodwin_003379\plaintext\searchable_transcript_pages" \
    "C:\Users\F0040RP\Dartmouth College Dropbox\Jeremy Mikecz\Quackbot\processed\dartmouth_medical_notebooks\tracy-and-rust\plaintext\searchable_transcript_pages" \
        --out outputs/merged 
        
"""

import argparse
import re
from pathlib import Path

# Folder names that don't identify a notebook. When choosing a default name,
# the script skips these and uses the next folder up instead, e.g.
# .../batcheller/plaintext/searchable_transcript_pages -> "batcheller".
GENERIC_FOLDER_NAMES = {
    "searchable_transcript_pages",
    "verbatim_transcript_pages",
    "plaintext",
}

# Page files are named <document>-<page part>.txt. The document is
# "medical-notes-" plus a shelfmark (ms1444-01-02) or a number (003444).
# The page part varies between notebooks, for example:
#   002r, 002v     folio 2, recto / verso (most notebooks)
#   002            no recto/verso given (chadbourne)
#   034v-035r      one file covering two pages (elder)
#   055v-01        slip inserted after folio 55 verso (j-s-goodwin)
#   add-001r       additional leaves, placed after the main pages (gale-2)
PAGE_NAME = re.compile(r"^(?P<doc>medical-notes-(?:ms\d+-\d+-\d+|\d+))-(?P<page>.+)$")
PAGE_PART = re.compile(r"^(?P<num>\d+)(?P<side>[rv]?)$", re.IGNORECASE)


def split_page_name(path):
    """Split a page file name into its document and page part.

    Args:
        path: Path to a page file such as medical-notes-ms1444-01-02-002r.txt.
    Returns:
        (document, page part), e.g. ("medical-notes-ms1444-01-02", "002r").
        Raises ValueError, naming the file and folder, if the name doesn't fit.
    """
    match = PAGE_NAME.match(path.stem)
    if not match:
        raise ValueError(
            f"File name doesn't look like medical-notes-<shelfmark>-<page>.txt: "
            f"{path.name}\n  in folder {path.parent}"
        )
    return match["doc"], match["page"]


def page_sort_key(path):
    """Return a key that sorts page files into reading order.

    Sorts by document, then by each dash-separated piece of the page part:
    numbers as numbers, recto before verso, and words (like "add") after
    numbers. So 9v < 10r, 055v < 055v-01 < 056r, and add-001r comes last.

    Args:
        path: Path to a page file.
    Returns:
        A tuple to sort by.
    """
    doc, page = split_page_name(path)
    pieces = []
    for piece in page.split("-"):
        match = PAGE_PART.match(piece)
        if match:
            pieces.append((0, int(match["num"]), match["side"].lower()))
        else:
            pieces.append((1, 0, piece.lower()))
    return doc, tuple(pieces)


def folio_of(page):
    """Return the folio a page part belongs to, or None if it has no r/v.

    Uses the first number in the page part: 055v-01 -> 55, add-004r -> add 4.

    Args:
        page: Page part of a file name, such as "002r" or "add-004r".
    Returns:
        A (prefix, folio number) pair, or None for names like "002" that
        don't say recto or verso (those may be page numbers, not folios).
    """
    prefix = []
    for piece in page.split("-"):
        match = PAGE_PART.match(piece)
        if match:
            return ("-".join(prefix), int(match["num"])) if match["side"] else None
        prefix.append(piece.lower())
    return None


def default_name(folder):
    """Return the name of the first folder in the path that isn't generic.

    Args:
        folder: Folder of page files.
    Returns:
        A short name for the notebook, skipping names in GENERIC_FOLDER_NAMES.
    """
    for part in [folder, *folder.parents]:
        if part.name.lower() not in GENERIC_FOLDER_NAMES:
            return part.name
    return folder.name


def merge_folder(folder, out_file):
    """Write all .txt pages in a folder to one file, in reading order.

    Args:
        folder: Folder containing the page .txt files.
        out_file: Path of the merged text file to write.
    Returns:
        A dict mapping each document name to the list of its page parts.
    """
    if not folder.is_dir():
        raise ValueError(f"Folder not found: {folder}")
    pages = sorted(folder.glob("*.txt"), key=page_sort_key)
    if not pages:
        raise ValueError(f"No .txt files found in {folder}")

    pages_per_doc = {}
    chunks = []
    for page in pages:
        doc, page_part = split_page_name(page)
        pages_per_doc.setdefault(doc, []).append(page_part)
        # A marker line before each page keeps track of where text came from.
        text = page.read_text(encoding="utf-8").strip()
        chunks.append(f"===== {page.stem} =====\n\n{text}\n")

    out_file.write_text("\n".join(chunks), encoding="utf-8")
    return pages_per_doc


def count_folios(page_parts):
    """Count distinct folios among page parts, or return "n/a" if none say r/v.

    Args:
        page_parts: List of page parts, such as ["001r", "001v", "002r"].
    Returns:
        The number of distinct folios, or "n/a".
    """
    folios = {folio_of(p) for p in page_parts} - {None}
    return len(folios) if folios else "n/a"


def write_summary(counts, summary_file):
    """Write a Markdown table of documents and folios for each merged file.

    Args:
        counts: Dict of merged file name -> {document name: list of page parts}.
        summary_file: Path of the .md file to write.
    """
    lines = [
        "# Merged transcriptions: summary",
        "",
        "A folio is one leaf; its recto (r) and verso (v) are two pages.",
        "Pages counts files: a file covering two pages, or an inserted slip,",
        "counts as one. Folios is n/a when file names don't give r or v.",
        "",
        "| Name | Documents | Folios | Pages |",
        "|---|---|---|---|",
    ]
    for folder, docs in counts.items():
        all_pages = [p for pages in docs.values() for p in pages]
        n_folios = count_folios(all_pages)
        n_pages = len(all_pages)
        lines.append(f"| {folder} | {len(docs)} | {n_folios} | {n_pages} |")

    lines += ["", "## Per document", "", "| Name | Document | Folios | Pages |"]
    lines.append("|---|---|---|---|")
    for folder, docs in counts.items():
        for doc, pages in docs.items():
            lines.append(f"| {folder} | {doc} | {count_folios(pages)} | {len(pages)} |")

    summary_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "folders", nargs="+", type=Path, help="Folders of page .txt files"
    )
    parser.add_argument(
        "--out", type=Path, default=Path("outputs/merged"), help="Output folder"
    )
    parser.add_argument(
        "--name",
        nargs="+",
        help="Names for the merged files, one per folder in the same order "
        "(default: the notebook's folder name, skipping generic names such as "
        "searchable_transcript_pages)",
    )
    args = parser.parse_args()

    names = args.name or [default_name(folder) for folder in args.folders]
    names = [name.removesuffix(".txt").removesuffix(".TXT") for name in names]
    if len(names) != len(args.folders):
        parser.error(
            f"--name got {len(names)} name(s) for {len(args.folders)} folder(s); "
            "give one name per folder"
        )
    # Two folders with the same name would overwrite each other's file.
    repeated = {name for name in names if names.count(name) > 1}
    if repeated:
        parser.error(
            f"More than one folder would be saved as: {', '.join(sorted(repeated))}. "
            "Use --name to give each folder its own name."
        )

    args.out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for folder, name in zip(args.folders, names):
        out_file = args.out / f"{name}.txt"
        counts[name] = merge_folder(folder, out_file)
        n_pages = sum(len(p) for p in counts[name].values())
        print(f"{name}: {n_pages} pages -> {out_file}")

    write_summary(counts, args.out / "summary.md")
    print(f"Summary -> {args.out / 'summary.md'}")


if __name__ == "__main__":
    main()
