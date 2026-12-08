"""Summarise the two Casebooks tables into reading material for pack writers.

Purpose: Pack writers need (a) the fully transcribed cases grouped by theme,
    to quote and learn from, and (b) counts from Napier's 30,000 cases, to
    know what was common and to keep the doctor's claims realistic. This
    script writes both, plus a random sample of ordinary cases for building
    test patients.

Inputs:  data/processed/casebooks_full_cases.csv     (from step 03)
         data/processed/casebooks_napier_1620-1634.csv (from step 01)
Outputs: outputs/casebooks/
           themes/<theme>.md     - every full case in one blog theme, ready to read
           themes_summary.csv    - one row per theme: how many cases, from whom,
                                   which edition topics, how common those topics were
           topic_counts.csv      - each edition topic: cases in Napier's table and
                                   among the full cases
           practice_in_numbers.md - who came to Napier in 1620-1634, and how
           sample_cases.csv      - random ordinary cases per common topic

Run (PowerShell or Git Bash, from the repository folder):
    uv run python scripts/casebooks/04_summarize.py
"""

import csv
import random
import re
from collections import Counter
from pathlib import Path
from statistics import median

FULL_CASES = Path("data/processed/casebooks_full_cases.csv")
NAPIER_CASES = Path("data/processed/casebooks_napier_1620-1634.csv")
OUT_DIR = Path("outputs/casebooks")

SEED = 2026  # fixed, so the same sample comes out every run
SAMPLE_PER_TOPIC = 20
N_SAMPLE_TOPICS = 15  # the commonest topics to sample from
# The vaguest topics say nothing about which pack a case belongs to.
VAGUE_TOPICS = {"unspecifiedMedical", "unknown"}
EDITION_URL = "https://casebooks.lib.cam.ac.uk/cases/"


def read_rows(path, step):
    """Read a CSV table into a list of dicts, or stop with a clear message.

    Args:
        path: Path to the CSV file.
        step: The script that makes the file, named in the message if it's missing.
    Returns:
        A list of dicts, one per row.
    """
    if not path.exists():
        raise SystemExit(f"{path} not found. Run {step} first.")
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def split(value):
    """Split a "; "-separated cell into a list, dropping empty values."""
    return [v for v in value.split("; ") if v]


def write_csv(path, rows, columns):
    """Write a list of dicts to a CSV file that opens cleanly in Excel."""
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def share(count, total):
    """Return a count as a percentage string, e.g. 86% or 1.5% (small shares keep a decimal)."""
    fraction = count / total
    return f"{fraction:.0%}" if fraction >= 0.1 else f"{fraction:.1%}"


def write_themes(full, napier_topics):
    """Write one Markdown file per blog theme, and a summary table of themes.

    Args:
        full: Rows of the full-cases table.
        napier_topics: Counter of edition topics in Napier's 1620-1634 table.
    Returns:
        The summary rows, commonest theme first.
    """
    themes_dir = OUT_DIR / "themes"
    themes_dir.mkdir(parents=True, exist_ok=True)
    themes = sorted({t for r in full for t in split(r["blog_categories"])})
    summary = []
    for theme in themes:
        cases = [r for r in full if theme in split(r["blog_categories"])]
        topics = Counter(
            t for r in cases for t in split(r["topics"]) if t not in VAGUE_TOPICS
        )
        top_topics = [t for t, _ in topics.most_common(3)]
        summary.append(
            {
                "theme": theme,
                "file": f"themes/{slug(theme)}.md",
                "full_cases": len(cases),
                "napier": sum(r["practitioner"] == "napier" for r in cases),
                "forman": sum(r["practitioner"] == "forman" for r in cases),
                "dated_1620_1634": sum(
                    "1620" <= r["date"][:4] <= "1634" for r in cases
                ),
                "treatment_left_out": sum(
                    r["elided_treatment"] == "yes" for r in cases
                ),
                "common_topics": "; ".join(top_topics),
                # How often Napier met these topics in his ordinary practice.
                "napier_1620_1634_cases_with_top_topic": napier_topics[top_topics[0]]
                if top_topics
                else 0,
            }
        )
        lines = [
            f"# Theme: {theme}",
            "",
            f"{len(cases)} fully transcribed cases from the Casebooks blog, oldest first.",
            "Text is the blog's modernised transcription; check quotations against",
            "the page image (the edition link) before using them in a pack.",
            "",
        ]
        for r in sorted(cases, key=lambda r: r["date"] or "9999"):
            lines += [
                f"## {r['case_id']}: {r['practitioner'].title()}, {r['date'] or 'undated'}",
                "",
                f"- Source: {r['manuscript']}; [edition and image]({EDITION_URL}{r['case_id']})",
                (
                    f"- Patient: {r['subject_name'] or 'not named'}"
                    f"{', ' + r['subject_sex'] if r['subject_sex'] else ''}"
                    f"{', age ' + r['subject_age'] if r['subject_age'] else ''}"
                ),
                f"- Edition topics: {r['topics'] or 'none'}",
                f"- Other blog themes: {r['blog_categories']}",
            ]
            if r["elided_treatment"] == "yes":
                lines.append("- Note: the blog leaves out (some of) the treatment")
            lines += ["", r["full_text"], ""]
        (themes_dir / f"{slug(theme)}.md").write_text(
            "\n".join(lines), encoding="utf-8"
        )
    summary.sort(key=lambda s: -s["full_cases"])
    return summary


def slug(text):
    """Turn a theme name into a file name, e.g. 'devil/haunted/possessed' -> 'devil-haunted-possessed'."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def practice_in_numbers(napier):
    """Return a short Markdown summary of who came to Napier, and how.

    Args:
        napier: Rows of Napier's 1620-1634 table.
    Returns:
        The Markdown text.
    """
    n = len(napier)
    years = Counter(r["date"][:4] for r in napier)
    sexes = Counter(r["subject_sex"] or "not given" for r in napier)
    ages = [int(r["subject_age"]) for r in napier if r["subject_age"].isdigit()]
    bands = Counter(min(a // 10 * 10, 60) for a in ages)
    topics = Counter(t for r in napier for t in split(r["topics"]))
    info = Counter(i for r in napier for i in split(r["info_types"]))
    consult_types = Counter(r["consultation_type"] for r in napier)

    def yes(column):
        return sum(r[column] == "yes" for r in napier)

    lines = [
        "# Napier's practice in numbers, 1620-1634",
        "",
        f"Based on {n:,} dated consultations in the Casebooks XML (step 01).",
        "Ages are unreliable (the edition says so) and are given as recorded.",
        "",
        "## How busy",
        "",
        (
            f"- About {n / 14.25:,.0f} consultations a year "
            f"(1634 is short because Napier died that April)."
        ),
        "- By year: " + ", ".join(f"{y} {c:,}" for y, c in sorted(years.items())),
        "",
        "## Who the patients were",
        "",
        "- Sex: " + ", ".join(f"{s} {share(c, n)}" for s, c in sexes.most_common()),
        f"- Age given for {share(len(ages), n)} of patients; median age {median(ages):.0f}.",
        "- Age bands: "
        + ", ".join(
            f"{'60+' if b == 60 else f'{b}-{b + 9}'} {share(c, len(ages))}"
            for b, c in sorted(bands.items())
        ),
        f"- Occupation recorded for {share(sum(bool(r['subject_occupation']) for r in napier), n)}.",
        "",
        "## How they consulted",
        "",
        (
            f"- The patient asked for themself in {share(yes('querent_is_subject'), n)} of cases;"
            " otherwise a relative, master or neighbour asked for them."
        ),
        f"- Urine is mentioned in {share(info['urine'], n)} of cases.",
        (
            f"- Questions about more than one person: "
            f"{share(sum(int(r['n_subjects']) > 1 for r in napier), n)}."
        ),
        "- Kind of consultation: "
        + ", ".join(f"{t} {share(c, n)}" for t, c in consult_types.most_common(3))
        + f", other kinds {share(n - sum(c for _, c in consult_types.most_common(3)), n)}",
        "",
        "## What Napier recorded",
        "",
        (
            f"- A judgment: {share(yes('has_judgment'), n)}; a treatment: {share(yes('has_treatment'), n)}"
            f"; a recipe: {share(yes('has_recipe'), n)}."
        ),
        (
            f"- Sigils (astrological charms) named as treatment: "
            f"{share(sum('sigil' in r['treatment_types'] for r in napier), n)}."
        ),
        f"- Notes beside the chart: {share(sum(bool(r['chart_notes']) for r in napier), n)}.",
        "",
        "## Commonest topics",
        "",
        "| Topic | Cases | Share |",
        "|---|---|---|",
        *(f"| {t} | {c:,} | {share(c, n)} |" for t, c in topics.most_common(25)),
        "",
    ]
    return "\n".join(lines)


def sample_cases(napier, topics):
    """Draw random ordinary cases for each of the commonest specific topics.

    Args:
        napier: Rows of Napier's 1620-1634 table.
        topics: Counter of edition topics in that table.
    Returns:
        Rows of the sample, each with the topic it was drawn for.
    """
    rng = random.Random(SEED)
    specific = [t for t, _ in topics.most_common() if t not in VAGUE_TOPICS]
    rows = []
    for topic in specific[:N_SAMPLE_TOPICS]:
        cases = [r for r in napier if topic in split(r["topics"])]
        for r in rng.sample(cases, min(SAMPLE_PER_TOPIC, len(cases))):
            rows.append({"sampled_for": topic, **r})
    return rows


def main():
    full = read_rows(FULL_CASES, "scripts/casebooks/03_extract_full_cases.py")
    napier = read_rows(NAPIER_CASES, "scripts/casebooks/01_parse.py")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    napier_topics = Counter(t for r in napier for t in split(r["topics"]))
    full_topics = Counter(t for r in full for t in split(r["topics"]))

    summary = write_themes(full, napier_topics)
    write_csv(OUT_DIR / "themes_summary.csv", summary, list(summary[0]))

    topic_rows = [
        {
            "topic": t,
            "napier_1620_1634_cases": napier_topics[t],
            "share_of_napier_cases": share(napier_topics[t], len(napier)),
            "full_cases": full_topics[t],
        }
        for t in sorted(
            set(napier_topics) | set(full_topics), key=lambda t: -napier_topics[t]
        )
    ]
    write_csv(OUT_DIR / "topic_counts.csv", topic_rows, list(topic_rows[0]))

    (OUT_DIR / "practice_in_numbers.md").write_text(
        practice_in_numbers(napier), encoding="utf-8"
    )

    sample = sample_cases(napier, napier_topics)
    write_csv(OUT_DIR / "sample_cases.csv", sample, list(sample[0]))

    # Sanity checks: every full case lands in at least one theme file.
    in_themes = sum(1 for r in full if split(r["blog_categories"]))
    assert in_themes == len(full), "Some full cases have no blog theme."

    print(f"Read {len(full)} full cases and {len(napier):,} Napier cases.")
    print(f"Themes: {len(summary)} files -> {OUT_DIR / 'themes'}")
    for s in summary[:10]:
        print(
            f"  {s['theme']:<32} {s['full_cases']:>3} cases  top topics: {s['common_topics']}"
        )
    print(f"Topics: {len(topic_rows)} -> {OUT_DIR / 'topic_counts.csv'}")
    print(f"Practice summary -> {OUT_DIR / 'practice_in_numbers.md'}")
    print(
        f"Sample: {len(sample)} cases over {N_SAMPLE_TOPICS} topics -> {OUT_DIR / 'sample_cases.csv'}"
    )


if __name__ == "__main__":
    main()
