"""Turn the Casebooks Project's master lists into readable pages and a names table.

Purpose: The Casebooks Project keeps its reference lists (topics, kinds of
    consultation, occupations, relationships, people) as TEI XML, which is
    hard to read. This script turns each list into a self-contained HTML page,
    styled like an early-modern printed book, with a search box. Each page
    opens in any browser, works offline, and prints to PDF. The very long
    lists of named people go into one CSV table instead.

Inputs:  the master-lists folder of the Casebooks data download, given on the
         command line. The files are only read, never changed.
Outputs (in outputs/casebooks/master-lists/):
    index.html               - title page linking to every list
    topics.html              - what consultations were about
    consultation-types.html  - kinds of entry (horary, decumbiture, ...)
    occupations.html         - occupations named in the casebooks
    relations.html           - relationships between people in the casebooks
    people-of-note.html      - scribes ("hands"), organizations and groups
    names.csv                - every named person, one row each

Run (PowerShell or Git Bash, from the repository folder):
    uv run python scripts/casebooks/05_master_lists.py "path/to/casebooks-data-master/master-lists"
"""

import argparse
import csv
import html
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from quackbot.casebooks import XML_ID, local

# Settings that may change.
OUT_DIR = Path("outputs/casebooks/master-lists")
SITE = "https://casebooks.lib.cam.ac.uk"
NAME_FILES = {  # file -> label used in the "list" column of names.csv
    "names-forman-only.xml": "Forman only",
    "names-napier-only.xml": "Napier only",
    "names-both-forman-napier.xml": "Forman and Napier",
}
SEX = {"0": "unknown", "1": "male", "2": "female", "9": "not applicable"}

T = "{http://www.tei-c.org/ns/1.0}"
CREDIT = (
    "Source: Lauren Kassell, Michael Hawkins, Robert Ralley, John Young, Joanne Edge, "
    "Janet Yvonne Martin-Portugues, and Natalie Kaoukji (eds.), "
    f'<a href="{SITE}">The Casebooks of Simon Forman and Richard Napier, 1596–1634</a>. '
    "Licensed under CC BY-NC-SA 4.0. Reformatted for the Dr. Quackbot hackathon."
)


# ---------------------------------------------------------------- reading XML


def load(path):
    """Read a Casebooks XML file.

    The files declare an external list of special characters (a DTD) that is
    not part of the download, so that declaration is removed before parsing.

    Args:
        path: Path to the XML file.
    Returns:
        The root element.
    """
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"<!DOCTYPE[^\[]*\[[^\]]*\]>", "", text)
    return ET.fromstring(text)


def plain(elem):
    """Return all the text inside an element as one tidy line."""
    if elem is None:
        return ""
    return re.sub(r"\s+", " ", "".join(elem.itertext())).strip()


def rich(elem):
    """Turn the mixed text of a description into safe HTML.

    Markup names the project used for its own coding (such as <val> or <gi>)
    are shown as small code-style words; links are pointed at the Casebooks
    website; pictures are left out.

    Args:
        elem: An XML element such as <desc> or <p>.
    Returns:
        An HTML string.
    """
    parts = [html.escape(elem.text or "")]
    for child in elem:
        name = local(child.tag)
        inner = rich(child)
        if name in {"gi", "att", "val", "ident", "tag"}:
            parts.append(f"<code>{inner}</code>")
        elif name == "hi":
            parts.append(f"<em>{inner}</em>")
        elif name == "ref":
            target = child.get("target", "")
            if target.startswith("/"):
                target = SITE + target
            elif re.fullmatch(r"(CASE|NOTE)\d+", target):  # a bare case number
                target = f"{SITE}/cases/{target}"
            parts.append(f'<a href="{html.escape(target)}">{inner}</a>')
        elif name == "p":
            parts.append(f"<p>{inner}</p>")
        elif name != "figure":
            parts.append(inner)
        parts.append(html.escape(child.tail or ""))
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def descriptions(elem):
    """Split an element's <desc> children into public text and editorial notes.

    Returns:
        A pair (public, editorial), each a list of HTML strings.
    """
    public, editorial = [], []
    for desc in elem.findall(T + "desc"):
        (editorial if desc.get("type") == "editorial" else public).append(rich(desc))
    return public, editorial


def node(name, key="", public=(), editorial=(), children=(), extra=""):
    """Bundle one list entry (or a section of entries) for the page writer."""
    return {
        "name": name,
        "key": key,
        "public": list(public),
        "editorial": list(editorial),
        "children": list(children),
        "extra": extra,
    }


# ------------------------------------------------------------ one reader per list


def read_topics(root):
    """Read topics.xml into a tree of nodes (Medical > Diseases of the mind > ...)."""

    def item(it):
        seg = it.find(T + "seg")
        public, editorial = descriptions(it)
        extra = ""
        if seg is not None and seg.get("type") == "editorial":
            extra = "Used by the editors but not offered as a search topic on the Casebooks website."
        sub = it.find(T + "list")
        kids = [item(c) for c in sub.findall(T + "item")] if sub is not None else []
        return node(plain(seg), it.get(XML_ID), public, editorial, kids, extra)

    top = root.find(f".//{T}body/{T}div/{T}list")
    return [item(it) for it in top.findall(T + "item")]


def read_consultation_types(root):
    """Read the taxonomy of entry types from consultation-types.xml.

    Returns:
        A pair: (tree of nodes, HTML of the project's note on what was transcribed).
    """

    def category(cat):
        descs = cat.findall(T + "desc")
        public, editorial = descriptions(cat)
        name = plain(descs[0])
        public = [p for p in public if p != html.escape(name)]
        kids = [category(c) for c in cat.findall(T + "category")]
        return node(name, cat.get(XML_ID), public, editorial, kids)

    taxonomy = root.find(f".//{T}classDecl/{T}taxonomy")
    tree = [category(c) for c in taxonomy.findall(T + "category")]
    sampling = root.find(f".//{T}samplingDecl")
    return tree, "".join(rich(p) for p in sampling.findall(T + "p"))


def read_occupations(root):
    """Read occupations.xml into sections A, B, C ... of alphabetical entries."""
    items = []
    for it in root.iter(T + "item"):
        public, editorial = descriptions(it)
        items.append(
            node(plain(it.find(T + "term")), it.get(XML_ID), public, editorial)
        )
    items.sort(key=lambda n: n["name"].lower())
    letters = sorted({n["name"][0].upper() for n in items})
    return [
        node(L, children=[n for n in items if n["name"][0].upper() == L])
        for L in letters
    ]


def read_relations(root):
    """Read relations.xml into sections (Family/friends, Household, ...).

    Each relation is shown by its named singular forms ("aunt · uncle"), with
    a link to its inverse ("niece · nephew"). The plural spellings are left out
    because they only repeat the singular ones.
    """
    entries = list(root.iter(T + "entry"))
    titles = {}
    for e in entries:
        # Male, female and either-sex forms are often spelled the same ("friend").
        forms = dict.fromkeys(
            plain(f.find(T + "orth")) for f in e.findall(T + "form") if f.get("n")
        )
        titles[e.get(XML_ID)] = " · ".join(forms) or e.get(XML_ID)

    sections = []
    for div in root.iter(T + "div"):
        kids = []
        for e in div.findall(T + "entry"):
            public, editorial = descriptions(e)
            for f in e.findall(T + "form"):
                for d in f.findall(T + "desc"):
                    label = f"<b>{html.escape(plain(f.find(T + 'orth')))}:</b> "
                    target = editorial if d.get("type") == "editorial" else public
                    target.append(label + rich(d))
            extra = ""
            inverse = e.find(T + "re")
            if inverse is not None:
                inv = inverse.get("corresp", "").lstrip("#")
                if inv == e.get(XML_ID):
                    extra = "The relation works the same in both directions."
                elif inv in titles:
                    extra = f'Seen from the other side: <a href="#{inv}">{html.escape(titles[inv])}</a>'
            kids.append(
                node(
                    titles[e.get(XML_ID)], e.get(XML_ID), public, editorial, extra=extra
                )
            )
        sections.append(node(div.get("type"), children=kids))
    return sections


def case_links(elem, limit=12):
    """Return HTML links to the cases an entry appears in (at most `limit`)."""
    cases = list(dict.fromkeys(c for c in case_ids(elem)))
    shown = ", ".join(f'<a href="{SITE}/cases/{c}">{c}</a>' for c in cases[:limit])
    more = f" and {len(cases) - limit:,} more" if len(cases) > limit else ""
    label = "Case" if len(cases) == 1 else "Cases"
    return f"{label}: {shown}{more}" if cases else ""


def case_ids(elem):
    """Return the case numbers (CASE123) an entry is linked to, in order."""
    return [link.get("sameAs", "").split("#")[0] for link in elem.findall(T + "link")]


def read_people_of_note(folder):
    """Read the scribes, organizations and groups into three sections."""
    hands = []
    for p in load(folder / "names-hands.xml").iter(T + "person"):
        public, editorial = [], []
        for note in p.findall(T + "note"):
            (editorial if note.get("type") == "editorial" else public).append(
                rich(note)
            )
        n = len(set(case_ids(p)))
        extra = f"Writes in {n:,} {'entry' if n == 1 else 'entries'}." if n else ""
        hands.append(
            node(
                full_name(p)["full_name"], p.get(XML_ID), public, editorial, extra=extra
            )
        )

    orgs = []
    for o in load(folder / "names-org.xml").iter(T + "org"):
        public = [f"A {o.get('type')}."] if o.get("type") else []
        orgs.append(
            node(
                plain(o.find(T + "orgName")) or "(unnamed)",
                o.get(XML_ID),
                public,
                extra=case_links(o),
            )
        )
    orgs.sort(key=lambda n: n["name"].lower())

    groups = []
    for g in load(folder / "names-personGrp.xml").iter(T + "personGrp"):
        names = full_name(g)
        traits = [plain(t) for t in g.findall(T + "trait")]
        sex = SEX.get(g.find(T + "sex").get("value"), "")
        title = names["full_name"] or (traits[0] if traits else "Unnamed group")
        public = [f"Group of {sex} people." if sex != "unknown" else "Group of people."]
        groups.append(node(title, g.get(XML_ID), public, extra=case_links(g)))
    groups.sort(key=lambda n: (n["name"] == "Unnamed group", n["name"].lower()))

    return [
        node("Hands (the writers of the casebooks)", children=hands),
        node("Organizations and ships", children=orgs),
        node("Groups of people", children=groups),
    ]


# ------------------------------------------------------------------ names.csv

NAME_COLUMNS = [
    "person_id",  # the project's ID, e.g. PERSON103
    "list",  # Forman only, Napier only, or Forman and Napier
    "full_name",  # e.g. "King Henry VIII"
    "title",  # e.g. "Bishop of Lincoln"
    "other_names",  # e.g. "maiden surname: Smith; variant forename: Jone"
    "sex",
    "birth",
    "death",
    "description",  # e.g. "Scotsman", for people known only by such a trait
    "n_cases",
    "case_ids",  # separated by "; "
]


NAME_ORDER = {"roleName": 0, "forename": 1, "nameLink": 2, "surname": 3, "genName": 4}


def full_name(person):
    """Build a person's name from the parts recorded in <persName>.

    The main name uses the prefix, forename(s), surname, and suffix such as
    "VIII". Maiden, married, and variant spellings go into other_names, so
    they are kept but don't clutter the main name.

    Args:
        person: A <person> or <personGrp> element.
    Returns:
        A dict with full_name, title, and other_names.
    """
    title, other, names = [], [], []
    for pers in person.findall(T + "persName"):
        # The XML gives the parts in any order; put them in the usual
        # English order (Mr Richard Napier Senior), not "Napier Richard".
        main, typed = [], []  # (position, text) pairs; typed = maiden, variant ...
        for part in pers:
            name, kind, text = local(part.tag), part.get("type"), plain(part)
            if not text or name in {"gap", "del"}:
                continue
            order = NAME_ORDER.get(name, 3)
            if name == "roleName" and kind == "additional":
                title.append(text)
            elif kind and name in {"forename", "surname"}:
                typed.append((kind, name, text, order))
            else:
                main.append((order, text))
        # With no plain surname (or no name at all), borrow one recorded
        # name for the main name, preferring the married surname:
        # "Agnes Bull", with "maiden surname: Atkinson" kept in other_names.
        if typed and not any(o == NAME_ORDER["surname"] for o, _ in main):
            typed.sort(key=lambda t: (t[1] != "surname", t[0] != "married"))
            if typed[0][1] == "surname" or not main:
                _, _, text, order = typed.pop(0)
                main.append((order, text))
        other += [f"{kind} {name}: {text}" for kind, name, text, _ in typed]
        names.append(" ".join(text for _, text in sorted(main, key=lambda m: m[0])))
    # A second <persName> is another way the person is recorded.
    names = list(dict.fromkeys(n for n in names if n))
    other += [f"also recorded as: {n}" for n in names[1:]]
    return {
        "full_name": names[0] if names else "",
        "title": "; ".join(title),
        "other_names": "; ".join(other),
    }


def life_event(person, tag):
    """Return a birth or death as 'YYYY-MM-DD HH:MM', or its text if undated."""
    event = person.find(T + tag)
    if event is None:
        return ""
    date, time = event.find(T + "date"), event.find(T + "time")
    when = [
        e.get("when") or e.get("notAfter") or e.get("notBefore") or ""
        for e in (date, time)
        if e is not None
    ]
    return " ".join(w for w in when if w).strip() or plain(event)


def read_names(folder):
    """Read every person in the three big name lists into rows for names.csv."""
    rows = []
    for file, label in NAME_FILES.items():
        for p in load(folder / file).iter(T + "person"):
            cases = list(dict.fromkeys(case_ids(p)))
            sex = p.find(T + "sex")
            rows.append(
                dict(
                    person_id=p.get(XML_ID),
                    list=label,
                    **full_name(p),
                    sex=SEX.get(sex.get("value"), "") if sex is not None else "",
                    birth=life_event(p, "birth"),
                    death=life_event(p, "death"),
                    description="; ".join(plain(t) for t in p.findall(T + "trait")),
                    n_cases=len(cases),
                    case_ids="; ".join(cases),
                )
            )
    return rows


# ---------------------------------------------------------------- writing HTML

CSS = """
:root { --ink:#2b1d0e; --faded:#6b5536; --rubric:#8b1a1a; --paper:#f4ead3; --rule:#b89b6a; }
* { box-sizing: border-box; }
body { margin:0; color:var(--ink); background:#d9c9a3;
  font-family: Garamond, "EB Garamond", "Palatino Linotype", "Book Antiqua", Palatino, Georgia, serif;
  font-size: 19px; line-height: 1.55; }
.page { max-width: 54rem; margin: 2rem auto; padding: 3rem 4rem 4rem;
  background: radial-gradient(ellipse at center, #faf3e0 0%, var(--paper) 60%, #e8d8b4 100%);
  box-shadow: 0 0 0 1px #c9b285, 0 0 40px rgba(60,40,10,.35); }
a { color: var(--rubric); }
h1, h2, h3, h4, h5 { font-weight: normal; font-variant: small-caps; letter-spacing: .04em; }
.title { text-align:center; border: 3px double var(--ink); padding: 1.6rem 1rem; margin-bottom: 2rem; }
.title h1 { font-size: 2.6rem; margin: .2rem 0; color: var(--rubric); line-height:1.1; }
.title .sub { font-style: italic; font-size: 1.15rem; }
.title .imprint { font-variant: small-caps; letter-spacing:.12em; margin-top: 1rem; font-size: .95rem; }
.fleuron { text-align:center; color: var(--rubric); font-size: 1.4rem; margin: 1.5rem 0; letter-spacing: 1rem; }
.intro > p:first-of-type::first-letter { float:left; font-size: 3.6rem; line-height: .9;
  padding: .3rem .5rem 0 0; color: var(--rubric); }
h2 { color: var(--rubric); font-size: 1.7rem; text-align:center; margin: 2.5rem 0 1rem;
  border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); padding: .3rem 0; }
h3 { font-size: 1.35rem; margin: 1.8rem 0 .4rem; border-bottom: 1px dotted var(--rule); }
h4, h5 { font-size: 1.15rem; margin: 1.4rem 0 .3rem; font-style: italic; }
section, .entry { scroll-margin-top: 6rem; }
.note > p:first-child { display: inline; }
.note p { margin: .2rem 0; }
.entry { margin: 0 0 1.1rem; padding-left: 1.2rem; text-indent: -1.2rem; }
.entry > * { text-indent: 0; }
.name { font-weight: bold; font-variant: small-caps; letter-spacing: .03em; }
.key { font-family: Consolas, "Courier New", monospace; font-variant: normal; font-style: normal;
  letter-spacing: 0; text-transform: none; font-size: .72rem; color: var(--faded); margin-left: .4rem; }
.desc p { margin: .3rem 0; }
.extra { font-size: .9rem; color: var(--faded); font-style: italic; }
.note { font-size: .82rem; line-height: 1.45; margin: .35rem 0 .35rem 1.2rem; padding: .35rem .7rem;
  border-left: 3px solid var(--rule); background: rgba(139,26,26,.05); color: #4a3820; }
.note::before { content: "Editor\\2019s note. "; font-variant: small-caps; font-style: italic; color: var(--rubric); }
code { font-family: Consolas, "Courier New", monospace; font-size: .85em; background: rgba(120,90,40,.12);
  padding: 0 .2em; border-radius: 2px; }
.toc { columns: 2; column-gap: 2.5rem; margin: 1rem 0 2rem; padding: 0; list-style: none; }
.toc li { break-inside: avoid; margin: .15rem 0; }
.toc a { text-decoration: none; color: var(--ink); border-bottom: 1px dotted var(--rule); }
.search { position: sticky; top: 0; background: var(--paper); padding: .6rem 0; z-index: 2;
  border-bottom: 1px solid var(--rule); margin-bottom: 1rem; }
.search input { width: 100%; font: inherit; padding: .4rem .7rem; border: 1px solid var(--rule);
  background: #fffaf0; color: var(--ink); }
.search .count { font-size: .85rem; color: var(--faded); font-style: italic; }
.hidden { display: none; }
footer { margin-top: 3rem; font-size: .8rem; color: var(--faded); text-align: center;
  border-top: 1px solid var(--rule); padding-top: 1rem; }
.catalogue dt { font-variant: small-caps; font-size: 1.3rem; margin-top: 1.2rem; }
.catalogue dd { margin: .2rem 0 0 1.5rem; }
@media (max-width: 700px) { .page { padding: 1.5rem; margin: 0; } .toc { columns: 1; } }
@media print { body { background: none; } .page { box-shadow: none; margin: 0; max-width: none; }
  .search { display: none; } }
"""

SEARCH_JS = """
const box = document.getElementById('q'), count = document.getElementById('count');
const entries = [...document.querySelectorAll('.entry')];
const sections = [...document.querySelectorAll('section')].reverse();
function filter() {
  const words = box.value.toLowerCase().split(/\\s+/).filter(Boolean);
  let shown = 0;
  for (const e of entries) {
    const hit = words.every(w => e.textContent.toLowerCase().includes(w));
    e.classList.toggle('hidden', !hit); if (hit) shown++;
  }
  // A heading stays visible while anything under it still matches.
  for (const s of sections) {
    const hit = !words.length || s.querySelector('.entry:not(.hidden)')
      || s.querySelector(':scope > .head').textContent.toLowerCase().includes(words.join(' '));
    s.classList.toggle('hidden', !hit);
    if (hit && words.length && !s.querySelector('.entry:not(.hidden)'))
      s.querySelectorAll('.entry').forEach(e => e.classList.remove('hidden'));
  }
  count.textContent = words.length ? `${shown} of ${entries.length} entries match` : `${entries.length} entries`;
}
box.addEventListener('input', filter); filter();
"""


def render_body(item):
    """Return the descriptions, notes and extra line of one node as HTML."""
    out = [
        f'<div class="desc">{"".join(f"<p>{p}</p>" if not p.startswith("<p>") else p for p in item["public"])}</div>'
    ]
    out += [f'<div class="note">{n}</div>' for n in item["editorial"]]
    if item["extra"]:
        out.append(f'<div class="extra">{item["extra"]}</div>')
    return "".join(out)


def render(item, level):
    """Return one node as HTML: a section with a heading if it has children,
    otherwise a single entry."""
    key = html.escape(item["key"] or "")
    keytag = f'<span class="key">{key}</span>' if key else ""
    if item["children"]:
        h = min(level, 5)
        anchor = key or re.sub(r"\W+", "-", item["name"].lower())
        inner = "".join(render(c, level + 1) for c in item["children"])
        return (
            f'<section id="{anchor}"><div class="head"><h{h}>{html.escape(item["name"])}{keytag}</h{h}>'
            f"{render_body(item)}</div>{inner}</section>"
        )
    return f'<div class="entry" id="{key}"><span class="name">{html.escape(item["name"])}</span>{keytag}{render_body(item)}</div>'


def count_entries(tree):
    """Count the leaf entries in a tree of nodes."""
    return sum(count_entries(n["children"]) if n["children"] else 1 for n in tree)


def page(title, subtitle, intro, body, search=True):
    """Wrap page content in the shared title block, styles, and footer."""
    search_html = (
        '<div class="search"><input id="q" type="search" placeholder="Search this list…" autocomplete="off">'
        '<div class="count" id="count"></div></div>'
        if search
        else ""
    )
    script = f"<script>{SEARCH_JS}</script>" if search else ""
    back = (
        ""
        if title == "The Casebooks Master Lists"
        else '<p><a href="index.html">← Return to the title page</a></p>'
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · Casebooks Master Lists</title><style>{CSS}</style></head>
<body><div class="page">
{back}
<div class="title"><div class="sub">The Casebooks of Simon Forman &amp; Richard Napier</div>
<h1>{html.escape(title)}</h1><div class="sub">{subtitle}</div>
<div class="imprint">Cambridge · 1596–1634</div></div>
<div class="intro">{intro}</div>
<div class="fleuron">❦︎ ❦︎ ❦︎</div>
{search_html}
{body}
<footer>{CREDIT}</footer>
</div>{script}</body></html>
"""


def list_page(title, subtitle, intro, tree):
    """Build a full page for one list: contents, then every section and entry."""
    has_sections = any(n["children"] for n in tree)
    toc = ""
    if has_sections:
        links = "".join(
            f'<li><a href="#{n["key"] or re.sub(r"[^a-z0-9]+", "-", n["name"].lower())}">{html.escape(n["name"])}</a></li>'
            for n in tree
        )
        toc = f'<h2>The Contents</h2><ul class="toc">{links}</ul>'
    body = toc + "".join(render(n, 2) for n in tree)
    return page(title, subtitle, intro, body)


# ------------------------------------------------------------------- the run

INTROS = {
    "topics": (
        "Wherein are set down the matters upon which folk did consult the astrologer",
        (
            "<p>Every consultation in the casebooks was given one or more <em>topics</em> by the "
            "project's editors: what the person was asking about. This list gives each topic, grouped as "
            "the editors grouped them, with their description of when it applies. The small code after each "
            "name is the key used in the case files (and in the <code>topics</code> column of this project's "
            "<code>casebooks_*.csv</code> tables).</p>"
        ),
    ),
    "consultation-types": (
        "Wherein the several kinds of entry are distinguished and explained",
        (
            "<p>Not every entry in the casebooks is a patient asking a question. The editors sorted the "
            "entries into the kinds below: questions about the moment they were asked (horary), the moment someone "
            "fell ill (decumbiture), a person's birth (nativity), and more. The key after each name is "
            "the value used in the case files.</p>"
        ),
    ),
    "occupations": (
        "Wherein are listed the trades, callings and stations of those named in the casebooks",
        (
            "<p>When an entry gives someone's occupation, the editors recorded it with one of the terms "
            "below. They are set out alphabetically, with notes on how each term was used in the period "
            "and by the editors.</p>"
        ),
    ),
    "relations": (
        "Wherein are set forth the bonds of kin, household, trade and enmity between persons",
        (
            "<p>Entries often say how the people in them were connected: a man asks about his wife, a "
            "master about his servant. These are the relationships the editors recorded, grouped by kind. "
            "Each one links to its counterpart seen from the other side (a master's servant, a servant's master).</p>"
        ),
    ),
    "people-of-note": (
        "Being the hands that wrote the books, with the companies, ships and groups therein named",
        (
            "<p>The writers of the casebooks are called <em>hands</em>: mostly Forman and Napier "
            "themselves, but also clerks, assistants and later annotators. Below them come the organizations, "
            "ships and groups of people that the entries mention. The tens of thousands of individual people "
            "named in the casebooks are not listed here. They are in the table <code>names.csv</code>, "
            "found next to this page.</p>"
        ),
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "folder", type=Path, help="the master-lists folder of the Casebooks data"
    )
    folder = parser.parse_args().folder
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    consult_tree, sampling = read_consultation_types(
        load(folder / "consultation-types.xml")
    )
    lists = {
        "topics": ("Topics", read_topics(load(folder / "topics.xml"))),
        "consultation-types": ("Kinds of Consultation", consult_tree),
        "occupations": (
            "Occupations",
            read_occupations(load(folder / "occupations.xml")),
        ),
        "relations": ("Relations", read_relations(load(folder / "relations.xml"))),
        "people-of-note": ("People of Note", read_people_of_note(folder)),
    }
    INTROS["consultation-types"] = (
        INTROS["consultation-types"][0],
        INTROS["consultation-types"][1] + f'<div class="note">{sampling}</div>',
    )

    # Sanity check: every record in the XML made it onto a page. In topics and
    # consultation types a heading is itself a record, so count every node;
    # elsewhere headings are only groupings (A, B, C...), so count entries.
    expected = {
        "topics": 452,
        "consultation-types": 89,
        "occupations": 315,
        "relations": 232,
        "people-of-note": 44 + 99 + 180,
    }
    for slug, (title, tree) in lists.items():
        n = (
            sum_nodes(tree)
            if slug in {"topics", "consultation-types"}
            else count_entries(tree)
        )
        if n != expected[slug]:
            print(f"WARNING: {slug} has {n} entries, expected {expected[slug]}")
        subtitle, intro = INTROS[slug]
        (OUT_DIR / f"{slug}.html").write_text(
            list_page(title, subtitle, intro, tree), encoding="utf-8"
        )
        print(f"{slug}.html: {n} entries")

    rows = read_names(folder)
    with open(OUT_DIR / "names.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=NAME_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    ids = [r["person_id"] for r in rows]
    assert len(ids) == len(set(ids)), "a person ID appears twice in the name lists"
    print(f"names.csv: {len(rows):,} people")

    languages = [plain(i) for i in load(folder / "languages.xml").iter(T + "item")]
    (OUT_DIR / "index.html").write_text(
        index_page(lists, len(rows), languages), encoding="utf-8"
    )
    print(f"index.html written; all files are in {OUT_DIR}")


def sum_nodes(tree):
    """Count every node in a tree, sections included (for topic-style lists,
    where a heading is itself a topic)."""
    return sum(1 + sum_nodes(n["children"]) for n in tree)


def index_page(lists, n_names, languages):
    """Build the title page that links to each list."""
    items = "".join(
        f'<dt><a href="{slug}.html">{title}</a></dt><dd><em>{INTROS[slug][0]}.</em></dd>'
        for slug, (title, _) in lists.items()
    )
    items += (
        f'<dt><a href="names.csv">Names</a> (a table)</dt><dd><em>Wherein {n_names:,} persons named in the '
        "casebooks are each given a row.</em> Opens in Excel. Columns: the project's ID, which practitioner's "
        "books the person appears in, their name, title, other spellings and maiden or married names, sex, "
        "birth, death, a description where no name is given, and the cases they appear in. Look up any case at "
        f"<code>{SITE}/cases/CASE&lt;number&gt;</code>.</dd>"
    )
    intro = (
        "<p>Between 1596 and 1634 the astrologer-physicians Simon Forman and Richard Napier recorded some "
        "eighty thousand consultations. The Casebooks Project at Cambridge transcribed and catalogued them, "
        "and kept its catalogues as reference lists in XML. Here they are set out to be read, for the use of "
        "participants in the Dr. Quackbot hackathon.</p>"
        "<p>Each page can be searched with the box at its top, and printed or saved as PDF from your browser. "
        "Short notes headed <em>Editor’s note</em> are the Casebooks editors’ guidance to their own "
        "transcribers. They are kept because they often explain how a word was used in the period.</p>"
    )
    body = f'<h2>The Catalogue</h2><dl class="catalogue">{items}</dl>'
    body += f"<p class='extra' style='text-align:center'>Languages found in the entries: {', '.join(languages)}.</p>"
    return page(
        "The Casebooks Master Lists",
        "Set forth in a readable form",
        intro,
        body,
        search=False,
    )


if __name__ == "__main__":
    main()
