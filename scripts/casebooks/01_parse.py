"""Turn Casebooks XML files into one table, one row per consultation.

Purpose: The Casebooks Project (Forman and Napier, 1596-1634) gives each
    consultation as its own TEI XML file. This script keeps one practitioner's
    cases from a range of years and writes them to a CSV table, so they can be
    counted and sampled instead of read one by one. The reading of each file
    is done by src/quackbot/casebooks.py.

Inputs:  the folder of case files (CASE1.xml, CASE2.xml, ...), given on the
         command line. The files are only read, never changed.
Outputs: data/processed/casebooks_napier_1620-1634.csv - one row per case
         (columns are listed in COLUMNS in src/quackbot/casebooks.py)

Run (PowerShell or Git Bash, from the repository folder):
    uv run python scripts/casebooks/01_parse.py "path/to/cambridge_quack_casebooks_1600s/cases"
"""

import argparse
import csv
from pathlib import Path

from quackbot.casebooks import COLUMNS, parse_case, practice_of

# Settings that may change.
PRACTICE = "napier"
START_YEAR = 1620
END_YEAR = 1634
OUT_FILE = Path(f"data/processed/casebooks_{PRACTICE}_{START_YEAR}-{END_YEAR}.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("cases", type=Path, help="Folder of CASEnnnn.xml files")
    args = parser.parse_args()

    files = sorted(args.cases.glob("CASE*.xml"), key=lambda p: int(p.stem[4:]))
    if not files:
        parser.error(f"No CASE*.xml files found in {args.cases}")
    print(f"{len(files):,} case files in {args.cases}")

    rows, undated = [], 0
    for path in files:
        if practice_of(path) != PRACTICE:
            continue
        row = parse_case(path)
        if not row["date"]:
            undated += 1
        elif START_YEAR <= int(row["date"][:4]) <= END_YEAR:
            rows.append(row)

    # Sanity checks, so silent problems show up here rather than later.
    ids = [r["case_id"] for r in rows]
    assert rows, "No cases matched. Check the folder and the settings at the top."
    assert len(ids) == len(set(ids)), "Some case IDs appear more than once."
    assert all(START_YEAR <= int(r["date"][:4]) <= END_YEAR for r in rows)

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig so the file opens with the right characters in Excel.
    with OUT_FILE.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"{PRACTICE} cases with no date (left out): {undated:,}")
    print(
        f"{PRACTICE} cases dated {START_YEAR}-{END_YEAR}: {len(rows):,} -> {OUT_FILE}"
    )
    print("\nShare of rows where each column is empty:")
    for column in COLUMNS:
        empty = sum(1 for r in rows if r[column] in ("", None))
        print(f"  {column:<20} {empty / len(rows):6.1%}")


if __name__ == "__main__":
    main()
