"""Read Casebooks Project XML files (Forman and Napier, 1596-1634).

Each consultation is one TEI XML file, CASEnnnn.xml. parse_case() turns one
file into a dict with one value per name in COLUMNS. Used by the scripts in
scripts/casebooks/.
"""

import re
import xml.etree.ElementTree as ET

NS = {
    "tei": "http://www.tei-c.org/ns/1.0",
    "cb": "http://www.magicandmedicine.hps.cam.ac.uk/ns/1.0",
}
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"

COLUMNS = [
    "case_id",  # e.g. CASE60116
    "practitioner",  # napier or forman
    "date",  # consultation date, YYYY-MM-DD (old-style Julian calendar)
    "date_type",  # "exact", or "not_before"/"not_after" when only a limit is known
    "weekday",
    "time",
    "consultation_type",  # horary, decumbiture, nativity, ...
    "manuscript",  # e.g. MS Ashmole 217, f. 43v
    "querent_name",  # the person who asked the question
    "querent_sex",
    "querent_age",
    "querent_occupation",
    "subject_name",  # the person the question was about
    "subject_sex",
    "subject_age",
    "subject_occupation",
    "querent_is_subject",  # yes/no: did the patient ask for themself?
    "n_subjects",
    "topics",  # the edition's topic keys, separated by "; "
    "has_judgment",  # yes/no: the entry records a judgment (not transcribed)
    "has_treatment",  # yes/no: the entry records a treatment (not transcribed)
    "treatment_types",  # e.g. sigil, when the edition names the kind
    "has_recipe",
    "info_types",  # other things the entry notes: urine, event, financial, ...
    "chart_notes",  # words written beside the astrological chart, e.g. "Cataract feared"
    "question_text",  # the transcribed question, in modernised spelling
]

# In a <choice> the edition gives alternative readings. Prefer the modernised
# or corrected reading; fall back to the original only when there is no other.
CHOICE_ORDER = ["reg", "corr", "expan", "reg_gloss", "orig", "sic", "abbr"]
# Deleted text, gaps, notes and chart placeholders are not part of the question.
# (Chart notes are kept separately, in the chart_notes column.)
SKIP_TAGS = {"del", "gap", "note", "figure"}


def local(tag):
    """Return a tag name without its namespace, e.g. '{...tei}reg' -> 'reg'."""
    return tag.rsplit("}", 1)[-1]


def pick_reading(choice):
    """Pick the preferred child of a <choice> element (see CHOICE_ORDER).

    Args:
        choice: A <choice> element.
    Returns:
        The chosen child element, or None if the choice is empty.
    """
    options = {}
    for child in choice:
        name = local(child.tag)
        if name == "reg" and child.get("type") == "gloss":
            name = "reg_gloss"
        options.setdefault(name, child)
    return next((options[n] for n in CHOICE_ORDER if n in options), None)


def readable_text(elem, skip_tags=SKIP_TAGS):
    """Return the text of an element in modernised spelling, as one line.

    Args:
        elem: An XML element, such as the <body> of a case.
        skip_tags: Tag names whose own text is left out.
    Returns:
        The text, with line breaks and repeated spaces collapsed.
    """
    parts = []

    def walk(e):
        name = local(e.tag)
        if name == "lb":
            parts.append(" ")
        elif name == "choice":
            chosen = pick_reading(e)
            if chosen is not None:
                walk_inside(chosen)
        elif name not in skip_tags:
            walk_inside(e)
        # Text after an element's closing tag belongs to its parent, so keep it
        # even when the element itself was skipped.
        parts.append(e.tail or "")

    def walk_inside(e):
        parts.append(e.text or "")
        for child in e:
            walk(child)

    walk_inside(elem)
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def person_details(person):
    """Return name, sex, age and occupation of a <person> element.

    Args:
        person: A <person> element, or None.
    Returns:
        A dict with keys name, sex, age, occupation (empty strings if unknown).
    """
    if person is None:
        return {"name": "", "sex": "", "age": "", "occupation": ""}

    def text_of(path):
        found = person.find(path, NS)
        if found is None:
            return ""
        return re.sub(r"\s+", " ", "".join(found.itertext())).strip()

    age = person.find("tei:age", NS)
    return {
        "name": text_of("tei:persName"),
        "sex": text_of("tei:sex"),
        "age": "" if age is None else age.get("value", text_of("tei:age")),
        "occupation": text_of("tei:occupation"),
    }


def consultation_date(setting):
    """Return the consultation date, how exact it is, and the weekday.

    Args:
        setting: The <settingDesc> element of a case.
    Returns:
        (date, date_type, weekday). date is "" when the case gives none.
    """
    date = setting.find("tei:p/tei:date", NS)
    if date is None:
        return "", "", ""
    for attribute, date_type in [
        ("when", "exact"),
        ("notBefore", "not_before"),
        ("notAfter", "not_after"),
    ]:
        if date.get(attribute):
            return date.get(attribute), date_type, date.get("n", "")
    return "", "", date.get("n", "")


def joined(values):
    """Join non-empty values with "; ", keeping each only once, in order."""
    return "; ".join(dict.fromkeys(v for v in values if v))


def parse_case(path):
    """Read one case file into a row of the table.

    Args:
        path: Path to a CASEnnnn.xml file.
    Returns:
        A dict with one value per name in COLUMNS.
    """
    root = ET.parse(path).getroot()
    header = root.find("tei:teiHeader", NS)
    setting = header.find("tei:profileDesc/tei:settingDesc", NS)
    consultation = setting.find("cb:consultation", NS)
    people = {p.get(XML_ID): p for p in header.iter(f"{{{NS['tei']}}}person")}

    def person_for(tag):
        ref = consultation.find(tag, NS)
        return None if ref is None else people.get(ref.get("ref", "").lstrip("#"))

    def has(tag):
        return "yes" if consultation.find(tag, NS) is not None else "no"

    def attributes(tag, attribute):
        return joined(e.get(attribute) for e in consultation.findall(tag, NS))

    querent_ref = consultation.find("cb:querent", NS)
    subject_refs = consultation.findall("cb:subject", NS)
    same_person = (
        querent_ref is not None
        and bool(subject_refs)
        and querent_ref.get("ref") == subject_refs[0].get("ref")
    )
    date, date_type, weekday = consultation_date(setting)
    time = setting.find("tei:p/tei:time", NS)
    category = header.find(".//tei:textClass/tei:catRef", NS)
    manuscript = header.find(".//tei:msIdentifier/tei:idno", NS)
    body = root.find("tei:text/tei:body", NS)
    chart_notes = [] if body is None else body.iter(f"{{{NS['tei']}}}note")

    return {
        "case_id": path.stem,
        "practitioner": attributes("cb:practice", "name"),
        "date": date,
        "date_type": date_type,
        "weekday": weekday,
        "time": "" if time is None else time.get("when", ""),
        "consultation_type": ""
        if category is None
        else category.get("target", "").lstrip("#"),
        "manuscript": "" if manuscript is None else (manuscript.text or "").strip(),
        **{
            f"querent_{k}": v
            for k, v in person_details(person_for("cb:querent")).items()
        },
        **{
            f"subject_{k}": v
            for k, v in person_details(person_for("cb:subject")).items()
        },
        "querent_is_subject": "yes" if same_person else "no",
        "n_subjects": len(subject_refs),
        "topics": attributes("cb:topic", "key"),
        "has_judgment": has("cb:judgment"),
        "has_treatment": has("cb:treatment"),
        "treatment_types": attributes("cb:treatment", "type"),
        "has_recipe": has("cb:recipe"),
        "info_types": attributes("cb:info", "type"),
        "chart_notes": joined(
            readable_text(n, skip_tags={"del", "gap"})
            for n in chart_notes
            if n.get("place") == "chart"
        ),
        "question_text": "" if body is None else readable_text(body),
    }


def practice_of(path):
    """Return the practitioner named in a case file, without parsing all of it.

    Reading the whole XML of ~80,000 files is slow, so callers can check this
    first and parse only the files they need.

    Args:
        path: Path to a CASEnnnn.xml file.
    Returns:
        The practice name, such as "napier", or "" if none is given.
    """
    match = re.search(r'<cb:practice name="(\w+)"', path.read_text(encoding="utf-8"))
    return match[1] if match else ""
