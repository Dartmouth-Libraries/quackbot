"""Build the hackathon group letters as styled HTML pages and PDFs.

Purpose: Each hackathon group gets a letter of welcome from the Hanover
    physician (1835), a postscript from Master John Smith of Boston (1635),
    and its group brief rewritten in period language. The text of each letter
    lives in its own HTML file in hackathon_dec-2026/group-letters/src/. This
    script wraps each one in the shared "old printed book" style (the same
    look as the Casebooks master-list pages) and prints it to PDF with
    Microsoft Edge or Google Chrome, which are already on most computers.

Inputs:  hackathon_dec-2026/group-letters/src/*.html  (the letter texts)
Outputs: hackathon_dec-2026/group-letters/<name>.html  (opens in any browser)
         hackathon_dec-2026/group-letters/<name>.pdf   (for sharing on screen)
         hackathon_dec-2026/group-letters/<name>_white.html and .pdf
             (the same letter on a plain white background, for printing)

Run (PowerShell or Git Bash, from the repository folder):
    uv run python scripts/make_group_letters.py
"""

import shutil
import subprocess
from pathlib import Path

# Settings that may change.
SRC_DIR = Path("hackathon_dec-2026/group-letters/src")
OUT_DIR = Path("hackathon_dec-2026/group-letters")
BROWSERS = [  # the first one found is used to print the PDFs
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge",
    "google-chrome",
    "chromium",
]

CSS = """
@page { size: Letter; margin: 0; }
:root { --ink:#2b1d0e; --faded:#6b5536; --rubric:#8b1a1a; --paper:#f4ead3; --rule:#b89b6a; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html { background: #d9c9a3; }
body { margin: 0; color: var(--ink);
  font-family: Garamond, "EB Garamond", "Palatino Linotype", "Book Antiqua", Palatino, Georgia, serif;
  font-size: 12pt; line-height: 1.42; }
.sheet { max-width: 8.5in; margin: 2rem auto; padding: .6in .8in .6in;
  -webkit-box-decoration-break: clone; box-decoration-break: clone;
  background: radial-gradient(ellipse at center, #faf3e0 0%, var(--paper) 60%, #e8d8b4 100%);
  box-shadow: 0 0 0 1px #c9b285, 0 0 40px rgba(60,40,10,.35); }
a { color: var(--rubric); }
h1, h2, h3 { font-weight: normal; font-variant: small-caps; letter-spacing: .04em; }
.title { text-align: center; border: 3px double var(--ink); padding: .8rem 1rem; margin-bottom: 1rem; }
.title .society { font-variant: small-caps; letter-spacing: .14em; font-size: 11pt; }
.title h1 { font-size: 22pt; margin: .2rem 0; color: var(--rubric); line-height: 1.1; }
.title .sub { font-style: italic; }
.title .imprint { font-variant: small-caps; letter-spacing: .12em; margin-top: .6rem; font-size: 10pt; }
.fleuron { text-align: center; color: var(--rubric); font-size: 15pt; margin: 1.1rem 0; letter-spacing: .8rem; }
.dateline { text-align: right; font-style: italic; margin-bottom: .6rem; }
.salutation { margin-bottom: .5rem; }
.letter p { margin: 0 0 .45rem; text-indent: 1.5em; text-align: justify; hyphens: auto; }
.letter p.salutation, .letter p.noindent { text-indent: 0; }
.letter > p.first::first-letter { float: left; font-size: 40pt; line-height: .85;
  padding: .2rem .4rem 0 0; color: var(--rubric); }
.closing { margin: .6rem 0 0 45%; text-indent: 0 !important; }
.closing .sig { font-variant: small-caps; letter-spacing: .06em; display: block; margin-top: .3rem; }
.leaf { margin: 1rem .3in 0; padding: .7rem 1.1rem .8rem; background: rgba(110,75,25,.10);
  border: 1px solid var(--rule); box-shadow: 2px 3px 0 rgba(90,60,20,.18);
  font-family: "Book Antiqua", "Palatino Linotype", Palatino, Georgia, serif;
  font-style: italic; font-size: 11pt; line-height: 1.38; break-inside: avoid; }
.leaf .label { font-style: normal; font-variant: small-caps; letter-spacing: .1em; color: var(--rubric);
  text-align: center; font-size: 10pt; margin-bottom: .5rem; }
.leaf p { margin: 0 0 .5rem; }
.leaf .sig { text-align: right; font-variant: small-caps; font-style: normal; }
.instructions { break-before: page; }
.instructions h2 { color: var(--rubric); font-size: 18pt; text-align: center; margin: 0 0 .6rem;
  border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); padding: .2rem 0; }
.instructions h3 { font-size: 14pt; margin: 1.2rem 0 .3rem; border-bottom: 1px dotted var(--rule);
  break-after: avoid; }
.instructions p, .instructions li { margin: .2rem 0; }
.instructions ul, .instructions ol { margin: .2rem 0 .4rem; padding-left: 1.4rem; }
.charge { font-style: italic; text-align: center; margin: 0 0 .8rem; }
dl.particulars { display: grid; grid-template-columns: max-content 1fr; gap: .15rem 1rem; margin: .4rem 0 .8rem; }
dl.particulars dt { font-variant: small-caps; color: var(--rubric); }
dl.particulars dd { margin: 0; }
.due { margin: .5rem 0 .3rem; padding: .35rem .7rem; border-left: 3px solid var(--rubric);
  background: rgba(139,26,26,.06); break-inside: avoid; }
.due b { font-variant: small-caps; color: var(--rubric); font-weight: normal; letter-spacing: .04em; }
.gloss { font-size: 10pt; color: var(--faded); }
code { font-family: Consolas, "Courier New", monospace; font-size: 9.5pt; background: rgba(120,90,40,.12);
  padding: 0 .2em; border-radius: 2px; }
footer { margin-top: 1.6rem; font-size: 9pt; color: var(--faded); text-align: center;
  border-top: 1px solid var(--rule); padding-top: .5rem; }
@media print { html, body { background: #efe3c6; } .sheet { margin: 0; box-shadow: none; max-width: none;
  min-height: 11in; } }
"""

# Added after CSS for the "_white" copies: plain white paper, so printers
# don't use up ink on the parchment colour. Text and red headings are kept.
WHITE_CSS = """
html, body, .sheet { background: #fff !important; }
.sheet { box-shadow: none; }
.leaf { background: none; box-shadow: none; }
.due { background: none; }
code { background: #f0f0f0; }
"""

FOOTER = (
    "Quackbot Hackathon · Dartmouth Libraries · 9 December 2026. "
    "The doctors are historical characters for education and entertainment; nothing they say is medical advice."
)


def wrap(body, title, css):
    """Put one letter's text inside a complete, self-contained HTML page.

    Args:
        body: The letter's HTML, as written in the src/ file.
        title: Text for the browser tab.
        css: The style sheet to use.
    Returns:
        The full HTML page as a string.
    """
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>{css}</style></head>
<body><div class="sheet">
{body}
<footer>{FOOTER}</footer>
</div></body></html>
"""


def find_browser():
    """Return the path of Edge or Chrome, or None if neither is installed."""
    for b in BROWSERS:
        found = shutil.which(b) or (b if Path(b).exists() else None)
        if found:
            return found
    return None


def print_pdf(browser, html_file, pdf_file):
    """Print an HTML file to PDF with a browser running in the background."""
    subprocess.run(
        [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_file.resolve()}",
            html_file.resolve().as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=120,
    )


def main():
    browser = find_browser()
    if browser is None:
        print("No Edge or Chrome found: writing HTML only, no PDFs.")
    sources = sorted(SRC_DIR.glob("*.html"))
    assert sources, f"no letter texts found in {SRC_DIR}"
    for src in sources:
        body = src.read_text(encoding="utf-8")
        title = f"Letter to {src.stem.split('_', 1)[-1].replace('-', ' ').title()}"
        for suffix, css in [("", CSS), ("_white", CSS + WHITE_CSS)]:
            html_file = OUT_DIR / f"{src.stem}{suffix}.html"
            html_file.write_text(wrap(body, title, css), encoding="utf-8")
            if browser:
                pdf_file = html_file.with_suffix(".pdf")
                print_pdf(browser, html_file, pdf_file)
                print(f"{html_file.name} and {pdf_file.name} written")
            else:
                print(f"{html_file.name} written")


if __name__ == "__main__":
    main()
