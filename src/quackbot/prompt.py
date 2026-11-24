"""Assemble a doctor's system prompt from the group's content.

Order: persona, scene, knowledge (each pack labelled by its source), patient.
Stable content comes first so that, where the model service supports prompt
caching, the unchanging start of the prompt can be reused between turns.

Inputs:  files loaded by content.py
Outputs: the system prompt as text, and an approximate token count.
"""

from quackbot.content import load_doctor, load_knowledge


def build_system_prompt(
    doctor: str, use_knowledge: bool = True, patient: dict | None = None
) -> tuple[str, list[str]]:
    """Build the full system prompt for one consultation.

    Args:
        doctor: e.g. "dartmouth" or "boston".
        use_knowledge: False leaves out the group's context packs, so the
            doctor can be compared with and without them.
        patient: a persona from content.load_patient(), or None.
    Returns:
        The prompt text, and the list of knowledge packs it includes.
    """
    parts = load_doctor(doctor)
    sections = [parts["persona"]]
    if parts["scene"]:
        sections.append("## The scene\n\n" + parts["scene"])

    packs = load_knowledge(doctor) if use_knowledge else []
    if packs:
        notes = "\n\n".join(
            f'<notes source="{label}">\n{text}\n</notes>' for label, text in packs
        )
        sections.append("## Notes from your teachers' lectures\n\n" + notes)

    if patient:
        # The doctor sees who walks in, but not their complaint: that has to
        # come out in conversation.
        sections.append(
            "## The patient before you\n\n"
            f"Name: {patient['name']}\nAge: {patient['age']}\nStation: {patient['station']}"
        )

    return "\n\n".join(sections), [label for label, _ in packs]


def estimate_tokens(text: str) -> int:
    """Roughly estimate how many tokens a text uses (about 4 characters each).

    Each model counts slightly differently, so treat this as a guide only.
    """
    return len(text) // 4
