"""Download the fully transcribed cases from the Casebooks Project blog.

Purpose: The Casebooks XML transcribes only the opening line of each case.
    The project's blog (casebooks.wordpress.com) has a few hundred cases
    transcribed in full, in modern spelling, tagged by theme. This script saves
    every blog post once, as it is, so later steps can read them offline.

Inputs:  the blog, through WordPress.com's public posts API (no login needed).
Outputs: one JSON file per post in the folder given on the command line,
         named after the post, e.g. case-78483.json. Each holds the post's
         ID, title, URL, date, tags, categories and text (as HTML).
         Posts already saved are skipped, so the script can be re-run.

Run (PowerShell or Git Bash, from the repository folder), giving a folder
outside the repository, e.g. beside the XML in the shared Dropbox:
    uv run python scripts/casebooks/02_download_full_cases.py "path/to/cambridge_quack_casebooks_1600s/full_cases"
"""

import argparse
import json
import time
import urllib.request
from pathlib import Path

API = "https://public-api.wordpress.com/rest/v1.1/sites/casebooks.wordpress.com/posts/"
FIELDS = "ID,slug,title,URL,date,tags,categories,content"
PER_PAGE = 100  # the most the API returns at once
PAUSE_SECONDS = 1  # be polite to the server between requests
HEADERS = {"User-Agent": "quackbot-research-script"}


def fetch_page(page):
    """Fetch one page of posts from the blog.

    Args:
        page: Page number, starting at 1.
    Returns:
        (posts, total): the posts on this page, and the blog's total post count.
    """
    url = f"{API}?number={PER_PAGE}&page={page}&order=ASC&fields={FIELDS}"
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.load(response)
    return data["posts"], data["found"]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path, help="Folder to save the posts in")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    posts, page, total = [], 1, None
    while total is None or len(posts) < total:
        batch, total = fetch_page(page)
        if not batch:
            break
        posts += batch
        page += 1
        time.sleep(PAUSE_SECONDS)

    new = 0
    for post in posts:
        path = args.out / f"{post['slug']}.json"
        if path.exists():
            continue
        # Keep only the names of tags and categories; the API adds much else.
        post["tags"] = sorted(post["tags"])
        post["categories"] = sorted(post["categories"])
        path.write_text(
            json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        new += 1

    # Sanity checks: the blog's own count should match what was fetched.
    slugs = [p["slug"] for p in posts]
    assert len(slugs) == len(set(slugs)), "Two posts share a name."
    n_cases = sum(1 for p in posts if p["slug"].startswith("case-"))
    print(f"Posts on the blog: {total}; fetched: {len(posts)}")
    print(f"Posts named case-NNNNN: {n_cases}; other posts: {len(posts) - n_cases}")
    print(f"Newly saved: {new}; already saved: {len(posts) - new} -> {args.out}")
    if len(posts) != total:
        print("WARNING: fetched a different number of posts than the blog reports.")


if __name__ == "__main__":
    main()
