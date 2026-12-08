"""Turn the downloaded blog posts into one table of fully transcribed cases.

Purpose: Each blog post (saved by step 02) gives one case in full, in modern
    spelling, with the blog's theme categories and tags. This script takes the
    plain text of each post and adds the case's details from its XML file
    (practitioner, date, manuscript, patient, topics, chart notes), so every
    case has its full text and its facts in one row.

Inputs:  1. the folder of posts saved by 02_download_full_cases.py
         2. the folder of CASEnnnn.xml files
         Both are given on the command line and only read, never changed.
Outputs: data/processed/casebooks_full_cases.csv - one row per case
         (columns are listed in COLUMNS below)

Run (PowerShell or Git Bash, from the repository folder):
    uv run python scripts/casebooks/03_extract_full_cases.py "path/to/cambridge_quack_casebooks_1600s/full_cases" "path/to/cambridge_quack_casebooks_1600s/cases"
"""

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup

from quackbot.casebooks import joined, parse_case

OUT_FILE = Path("data/processed/casebooks_full_cases.csv")

# Details taken from each case's XML file (see src/quackbot/casebooks.py).
XML_COLUMNS = [
    "practitioner",
    "date",
    "manuscript",
    "subject_name",
    "subject_sex",
    "subject_age",
    "querent_is_subject",
    "topics",
    "chart_notes",
    "has_judgment",
    "has_treatment",
]
COLUMNS = [
    "case_id",
    *XML_COLUMNS,
    "blog_categories",  # the blog's themes, e.g. witchcraft; love
    "blog_tags",
    "blog_urls",  # more than one when the blog posted the case twice
    "shared_post",  # yes when one post holds more than one case
    "elided_treatment",  # yes when the blog writes e.g. "[Lengthy treatment.]" instead of the text
    "n_words",
    "full_text",  # the blog's transcription, in modern spelling
]

CASE_LINK = re.compile(r"cases/(CASE\d+)")
# Bracketed notes where the blog left treatment out, e.g. "[Treatment information.]"
ELIDED_TREATMENT = re.compile(r"\[[^\]]*\btreatment\b[^\]]*\]", re.IGNORECASE)


def post_text(html):
    """Return the plain text of a post, without the closing link to the edition.

    Args:
        html: The post's content, as HTML.
    Returns:
        The text, one line per line of the post.
    """
    soup = BeautifulSoup(html, "html.parser")
    for link in soup.find_all("a", href=CASE_LINK):
        link.decompose()  # the "Edition and image for CASEnnnn" link
    for br in soup.find_all("br"):
        br.replace_with("\n")
    lines = (line.strip() for line in soup.get_text().splitlines())
    return "\n".join(line for line in lines if line)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("posts", type=Path, help="Folder of posts saved by step 02")
    parser.add_argument("cases", type=Path, help="Folder of CASEnnnn.xml files")
    args = parser.parse_args()

    post_files = sorted(args.posts.glob("*.json"))
    if not post_files:
        parser.error(f"No .json files found in {args.posts}")

    # A case can appear in more than one post (posted under two themes), and one
    # post can hold two cases, so collect the posts for each case first.
    posts_by_case, no_case = {}, []
    for path in post_files:
        post = json.loads(path.read_text(encoding="utf-8"))
        case_ids = list(dict.fromkeys(CASE_LINK.findall(post["content"])))
        if not case_ids:
            no_case.append(path.stem)
        for case_id in case_ids:
            post["n_cases"] = len(case_ids)
            posts_by_case.setdefault(case_id, []).append(post)

    rows, missing_xml, differing_text = [], [], []
    for case_id, posts in posts_by_case.items():
        xml_file = args.cases / f"{case_id}.xml"
        if not xml_file.exists():
            missing_xml.append(case_id)
            continue
        details = parse_case(xml_file)
        texts = [post_text(p["content"]) for p in posts]
        if len(set(texts)) > 1:
            differing_text.append(case_id)
        text = max(texts, key=len)  # when posted twice, keep the fuller text
        rows.append(
            {
                "case_id": case_id,
                **{c: details[c] for c in XML_COLUMNS},
                "blog_categories": joined(c for p in posts for c in p["categories"]),
                "blog_tags": joined(t for p in posts for t in p["tags"]),
                "blog_urls": joined(p["URL"] for p in posts),
                "shared_post": "yes" if any(p["n_cases"] > 1 for p in posts) else "no",
                "elided_treatment": "yes" if ELIDED_TREATMENT.search(text) else "no",
                "n_words": len(text.split()),
                "full_text": text,
            }
        )
    rows.sort(key=lambda r: int(r["case_id"][4:]))

    # Sanity checks.
    ids = [r["case_id"] for r in rows]
    assert len(ids) == len(set(ids)), "Some case IDs appear more than once."
    assert all(r["full_text"] for r in rows), "Some cases have no text."

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig so the file opens with the right characters in Excel.
    with OUT_FILE.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Posts read: {len(post_files)}; cases found: {len(posts_by_case)}")
    print(f"Posts with no case link (left out): {', '.join(no_case) or 'none'}")
    print(f"Cases with no XML file (left out): {', '.join(missing_xml) or 'none'}")
    print(
        f"Cases posted twice with different text: {', '.join(differing_text) or 'none'}"
    )
    print(f"Cases written: {len(rows)} -> {OUT_FILE}")
    print("\nBy practitioner:", dict(Counter(r["practitioner"] for r in rows)))
    decades = Counter(f"{r['date'][:3]}0s" if r["date"] else "undated" for r in rows)
    print("By decade:", dict(sorted(decades.items())))
    print(
        f"Dated 1620-1634: {sum(1 for r in rows if '1620' <= r['date'][:4] <= '1634')}"
    )
    print(
        f"Treatment left out by the blog: {sum(r['elided_treatment'] == 'yes' for r in rows)}"
    )
    words = sorted(r["n_words"] for r in rows)
    print(f"Words per case: median {words[len(words) // 2]}, longest {words[-1]}")


if __name__ == "__main__":
    main()
