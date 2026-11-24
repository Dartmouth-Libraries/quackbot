"""Load the group's content files from the content/ folder.

Inputs:  content/doctors/<doctor>/persona.md and scene.md
         content/knowledge/<doctor>/packs/*.md
         content/patients/*.yaml
Outputs: plain Python strings and dictionaries for prompt.py to assemble.
"""

import re
from pathlib import Path

import yaml

# The repository root is two folders above this file (src/quackbot/).
ROOT_DIR = Path(__file__).resolve().parents[2]
CONTENT_DIR = ROOT_DIR / "content"

PATIENT_FIELDS = ["name", "age", "station", "complaint", "opening_line", "source"]


def read_markdown(path: Path) -> str:
    """Read a Markdown file, dropping <!-- notes --> meant only for the group.

    Args:
        path: the file to read.
    Returns:
        The file's text without HTML comments, trimmed.
    """
    text = path.read_text(encoding="utf-8")
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL).strip()


def list_doctors() -> list[str]:
    """Return the names of the doctors, one per folder in content/doctors/."""
    return sorted(p.name for p in (CONTENT_DIR / "doctors").iterdir() if p.is_dir())


def load_doctor(doctor: str) -> dict:
    """Load a doctor's persona and scene.

    Args:
        doctor: folder name in content/doctors/, e.g. "dartmouth".
    Returns:
        A dictionary with "persona" and "scene" text.
    """
    folder = CONTENT_DIR / "doctors" / doctor
    if not folder.is_dir():
        raise SystemExit(
            f"No doctor called '{doctor}'. Choose one of: {', '.join(list_doctors())}"
        )
    persona = read_markdown(folder / "persona.md")
    if not persona:
        raise SystemExit(f"{folder / 'persona.md'} is empty.")
    scene_file = folder / "scene.md"
    scene = read_markdown(scene_file) if scene_file.exists() else ""
    return {"persona": persona, "scene": scene}


def load_knowledge(doctor: str) -> list[tuple[str, str]]:
    """Load every context pack for a doctor.

    Files whose names start with "_" are templates and are skipped.

    Args:
        doctor: folder name in content/knowledge/, e.g. "dartmouth".
    Returns:
        A list of (label, text) pairs, where the label is the pack's file path
        relative to content/, so the doctor's sources stay traceable.
    """
    packs_dir = CONTENT_DIR / "knowledge" / doctor / "packs"
    if not packs_dir.is_dir():
        return []
    packs = []
    for path in sorted(packs_dir.glob("*.md")):
        if path.name.startswith("_"):
            continue
        text = read_markdown(path)
        if text:
            packs.append((path.relative_to(CONTENT_DIR).as_posix(), text))
    return packs


def load_patient(name_or_path: str) -> dict:
    """Load a patient persona from content/patients/.

    Args:
        name_or_path: a file name in content/patients/ (with or without
            ".yaml"), or a path to a YAML file anywhere.
    Returns:
        The persona as a dictionary.
    """
    path = Path(name_or_path)
    if not path.exists():
        path = CONTENT_DIR / "patients" / name_or_path
        if path.suffix != ".yaml":
            path = path.with_suffix(".yaml")
    if not path.exists():
        raise SystemExit(f"No patient file found for '{name_or_path}'.")
    patient = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    # Catch half-finished personae here, with a clear message, rather than
    # sending the doctor an incomplete patient.
    missing = [field for field in PATIENT_FIELDS if not patient.get(field)]
    if missing:
        raise SystemExit(f"{path.name} is missing: {', '.join(missing)}")
    return patient
