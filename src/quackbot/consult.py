"""Hold a consultation in the terminal, or export a prompt to paste into a Claude Project.

Inputs:  the doctor, the knowledge switch, and an optional patient.
Outputs: runs/<date>_<doctor>_... .md, a transcript saved after every turn
         (chat), or the assembled prompt (export).
"""

from datetime import datetime

import openai

from quackbot.content import ROOT_DIR, load_patient
from quackbot.llm import get_settings, stream_reply
from quackbot.prompt import build_system_prompt, estimate_tokens

MAX_TURNS = 20  # the brief's turn cap: 15-20 patient messages per consultation
RUNS_DIR = ROOT_DIR / "runs"


def run_name(
    kind: str, doctor: str, use_knowledge: bool, patient_file: str | None
) -> str:
    """Make a file name such as 2026-12-08_1015_chat_dartmouth_knowledge_example_farmer.md."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    knowledge = "knowledge" if use_knowledge else "no-knowledge"
    patient = f"_{patient_file.removesuffix('.yaml')}" if patient_file else ""
    return f"{stamp}_{kind}_{doctor}_{knowledge}{patient}.md"


def save_transcript(path, header: str, messages: list[dict]) -> None:
    """Write the conversation, then the full system prompt, to a Markdown file.

    Args:
        path: where to save it.
        header: the run details (doctor, model, knowledge loaded, etc.).
        messages: the system prompt followed by the conversation.
    """
    speakers = {"user": "Patient", "assistant": "Doctor"}
    turns = [f"**{speakers[m['role']]}:** {m['content']}" for m in messages[1:]]
    text = (
        header
        + "\n\n## Conversation\n\n"
        + "\n\n".join(turns)
        + "\n\n## System prompt used\n\n````\n"
        + messages[0]["content"]
        + "\n````\n"
    )
    path.write_text(text, encoding="utf-8")


def describe_run(
    doctor: str,
    use_knowledge: bool,
    packs: list[str],
    patient: dict | None,
    system_prompt: str,
) -> str:
    """Summarise a run's settings for the terminal and the transcript header."""
    lines = [
        f"- Doctor: {doctor}",
        f"- Group knowledge: {'on' if use_knowledge else 'off'}"
        + (f" (packs loaded: {', '.join(packs)})" if packs else " (no packs loaded)"),
        f"- Patient: {patient['name'] if patient else 'none chosen'}",
        f"- System prompt: about {estimate_tokens(system_prompt):,} tokens",
    ]
    return "\n".join(lines)


def chat(
    doctor: str, use_knowledge: bool = True, patient_file: str | None = None
) -> None:
    """Hold a consultation in the terminal and save the transcript to runs/.

    Args:
        doctor: e.g. "dartmouth".
        use_knowledge: False runs the doctor without the group's context packs.
        patient_file: optional persona file name in content/patients/.
    """
    patient = load_patient(patient_file) if patient_file else None
    system_prompt, packs = build_system_prompt(doctor, use_knowledge, patient)
    model = get_settings()["model"]
    details = (
        describe_run(doctor, use_knowledge, packs, patient, system_prompt)
        + f"\n- Model: {model}"
    )
    print(details)

    RUNS_DIR.mkdir(exist_ok=True)
    path = RUNS_DIR / run_name("chat", doctor, use_knowledge, patient_file)
    header = f"# Consultation, {datetime.now():%Y-%m-%d %H:%M}\n\n{details}"
    messages = [{"role": "system", "content": system_prompt}]

    if patient:
        print(
            f"\nYou are playing {patient['name']}. Your complaint: {patient['complaint']}"
        )
    print(f"Type your messages. Type 'quit' to end. Limit: {MAX_TURNS} messages.\n")

    next_message = patient["opening_line"] if patient else None
    for _ in range(MAX_TURNS):
        if next_message:
            print(f"Patient: {next_message}")
        else:
            try:
                while not next_message:
                    next_message = input("Patient: ").strip()
            except (EOFError, KeyboardInterrupt):
                # Ctrl+C or Ctrl+Z ends the consultation like typing "quit".
                next_message = "quit"
        if next_message.lower() == "quit":
            break

        messages.append({"role": "user", "content": next_message})
        print("\nDoctor: ", end="", flush=True)
        reply = ""
        try:
            for piece in stream_reply(messages):
                print(piece, end="", flush=True)
                reply += piece
        except openai.APIConnectionError:
            raise SystemExit(
                f"\n\nCould not reach the model service at {get_settings()['base_url']}.\n"
                "If chat.dartmouth.edu is down, run `uv run quackbot prompt ...` instead "
                "and paste the result into a Claude Project."
            )
        print("\n")
        messages.append({"role": "assistant", "content": reply})
        # Save after every turn so nothing is lost if the conversation breaks off.
        save_transcript(path, header, messages)
        next_message = None
    else:
        print("[The consultation has reached its limit. The doctor bids you good day.]")

    print(f"Transcript saved to {path.relative_to(ROOT_DIR)}")


def export_prompt(
    doctor: str, use_knowledge: bool = True, patient_file: str | None = None
) -> None:
    """Write the assembled system prompt to runs/, ready to paste into a Claude Project.

    Args:
        doctor: e.g. "dartmouth".
        use_knowledge: False leaves out the group's context packs.
        patient_file: optional persona file name in content/patients/.
    """
    patient = load_patient(patient_file) if patient_file else None
    system_prompt, packs = build_system_prompt(doctor, use_knowledge, patient)
    RUNS_DIR.mkdir(exist_ok=True)
    path = RUNS_DIR / run_name("prompt", doctor, use_knowledge, patient_file)
    path.write_text(system_prompt + "\n", encoding="utf-8")

    print(describe_run(doctor, use_knowledge, packs, patient, system_prompt))
    print(f"\nPrompt saved to {path.relative_to(ROOT_DIR)}")
    print("Paste its contents into the Claude Project's instructions.")
    if patient:
        print(
            f"\nThen start the chat with the patient's opening line:\n  {patient['opening_line']}"
        )
