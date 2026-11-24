"""The `quackbot` command.

    uv run quackbot chat dartmouth [--no-knowledge] [--patient example_farmer]
    uv run quackbot prompt dartmouth [--no-knowledge] [--patient example_farmer]

`chat` holds a consultation in the terminal through the model service.
`prompt` only assembles the doctor's instructions into a file in runs/, for
pasting into a Claude Project. It needs no model service.
"""

import argparse

from quackbot.consult import chat, export_prompt
from quackbot.content import list_doctors


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(
        prog="quackbot", description="Consult Dr. Quackbot's historical doctors."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("chat", "hold a consultation in the terminal"),
        ("prompt", "save the assembled prompt to paste into a Claude Project"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("doctor", choices=list_doctors())
        command.add_argument(
            "--no-knowledge",
            action="store_true",
            help="leave out the group's context packs",
        )
        command.add_argument(
            "--patient", help="a patient file in content/patients/, e.g. example_farmer"
        )

    args = parser.parse_args()
    run = chat if args.command == "chat" else export_prompt
    run(args.doctor, use_knowledge=not args.no_knowledge, patient_file=args.patient)


if __name__ == "__main__":
    main()
