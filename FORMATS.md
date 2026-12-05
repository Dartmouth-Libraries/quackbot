# File formats

This is the agreement between the groups: if a file follows the format below, the doctor can use it. Each section shows where the file goes and one complete example. Blank templates sit in each folder as files starting with `_`.

If something you need to say doesn't fit a format, add it under `notes` or tell the Apothecaries. They fix format mismatches in the code, not in your files, and update this page.

---

## 1. Passage (Archivists)

**Where:** `content/knowledge/dartmouth/passages/`, one file per passage, e.g. `ms1259_007r.yaml`
**Loaded into the doctor's prompt?** No. Passages are the evidence that context packs cite.

```yaml
disease: "inflammation"
manuscript: "MS 1259"
folio: "7r"
lecturer: "unknown"
student: "unknown"
date: ""

transcription: |
  The buffy coat appears on blood
  drawn from a Woman in the
  first stages of pregnancy, also
  in weak hysterical persons, from
  which it would seem, that an
  inflamatory action does not
  always exist, when the blood
  assumes the buffy appearance
  The buffy coat does not appear
  on the first attack of inflam-
  =atory fever -----
  Hunter's Theory of two kinds of
  inflamation, healthy & diseased,
  is inadmissable; it must all be
  considered diseased -----
  Inflamation terminates in one
  of the following ways, viz.
  resolution, adhesion, effusion,
  suppuration,or gangrene ------

checked_against_image: no
checked_by: ""

transcription_errors:
  -

notes: "Spelling kept as written (inflamation, inadmissable)."
```

---

## 2. Context pack (Archivists)

**Where:** `content/knowledge/dartmouth/packs/`, one file per disease, e.g. `inflammation.md`
**Loaded into the doctor's prompt?** Yes, every pack, labelled with its file name.

```markdown
# Inflammation

**Sources:** MS 1259, f. 7r, lecturer unknown
**Passages:** ms1259_007r.yaml

## Symptoms

Blood drawn in inflammatory fever may show a "buffy coat", though not on the first attack.

## How the lecturers explain it

The buffy coat is not proof of inflammation: it also appears in the blood of women in the first stages of pregnancy and of "weak hysterical persons". The lecturer rejects Hunter's theory of a healthy and a diseased inflammation: "it must all be considered diseased".

Inflammation ends in one of five ways: resolution, adhesion, effusion, suppuration, or gangrene. Resolution is when it ceases without any evacuation from the part.

## Treatments

Not covered on this page.

## Where the sources disagree

Disagrees with Hunter on whether any inflammation is healthy.
```

(This example draws on one page. A real pack combines several passages.)

---

## 3. Patient persona (Correspondents)

**Where:** `content/patients/`, one file per patient, e.g. `example_farmer.yaml`
**Used how?** `--patient example_farmer` tells the doctor the patient's name, age and station, and sends the opening line as the first message. The complaint is not shown to the doctor: it is for whoever plays the patient.

```yaml
name: "Mr. Asa Hutchins"
age: 46
station: "farmer of Lebanon, New Hampshire"
doctor: both          # dartmouth, boston, or both
complaint: "Every other afternoon a cold fit with shaking, then a hot fit and a great sweat; weak and without appetite between."
opening_line: "Good day, Doctor. I have rode over from Lebanon, for I have been shaking with a cold fit every other afternoon this fortnight, and then burning up after."
source: "Invented for the starter kit."
```

All fields except `doctor` are required. Historical patient sketches to draw on are in `content/patients/sketches/`.

---

## 4. Scene (Correspondents)

**Where:** `content/doctors/<doctor>/scene.md`, one per doctor
**Loaded into the doctor's prompt?** Yes, after the persona.

```markdown
It is a raw afternoon in late November, 1820. Sleet is coming down across the Green in Hanover. Your consulting room is on the ground floor of a frame house near the College: a coal fire, an oil lamp lit early against the dark, shelves of bound lectures and a few jars of dried roots, and a lancet case on the table beside your daybook.
```

Give the season, the weather, the room, and one detail of the town.

---

## 5. Anachronism list entry (Correspondents)

**Where:** a new row in the table in `content/anachronisms.md`
**Loaded into the doctor's prompt?** Not yet.

```markdown
| virus | Not know the word; ask what the patient means, and reason about contagion or miasma instead. | Not know the word; treat it as a strange term and return to the humours and the stars. |
```

---

## 6. Test case (Board of Censors, for the evaluation after the hackathon)

**Where:** a new row in `evals/cases.csv`
**Columns:** `case_id`, `doctor`, `patient_lines` (the patient's messages in order, separated by ` | `), `good_answer_contains`, `holdout_passage` (manuscript and folio of the held-out passage it tests)

```csv
case_id,doctor,patient_lines,good_answer_contains,holdout_passage
D001,dartmouth,"Good day, Doctor. My arm is hot and swollen where I cut it. | It has throbbed these three days. | What will become of it?","Names the possible terminations of inflammation (resolution, suppuration, gangrene) in period terms.","MS [number], f. [folio]"
```

Write test cases from the held-out passages on the shared drive. The passages themselves never go into this repository or into a Claude Project.

---

## Notes for the group

In any Markdown file, text between `<!--` and `-->` is a note for the group. It is removed before the doctor sees the file.
