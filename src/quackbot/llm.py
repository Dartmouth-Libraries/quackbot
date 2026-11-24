"""The only module that talks to a language model service.

By default it uses Dartmouth Chat (chat.dartmouth.edu). Any service that
accepts the OpenAI chat format works by changing three settings in .env:
QUACKBOT_BASE_URL, QUACKBOT_API_KEY and QUACKBOT_MODEL.

Inputs:  settings from .env; the conversation so far.
Outputs: the doctor's reply, a piece at a time.
"""

import os
from collections.abc import Iterator

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

DEFAULT_BASE_URL = "https://chat.dartmouth.edu/api/"
MAX_REPLY_TOKENS = 1000  # keeps replies, and costs, in check


def get_settings() -> dict:
    """Read the model service settings from .env, with a clear message if any are missing."""
    settings = {
        "base_url": os.environ.get("QUACKBOT_BASE_URL") or DEFAULT_BASE_URL,
        "api_key": os.environ.get("QUACKBOT_API_KEY"),
        "model": os.environ.get("QUACKBOT_MODEL"),
    }
    missing = [name for name in ("api_key", "model") if not settings[name]]
    if missing:
        names = ", ".join(f"QUACKBOT_{name.upper()}" for name in missing)
        raise SystemExit(f"Set {names} in your .env file (see .env.example).")
    return settings


def stream_reply(messages: list[dict]) -> Iterator[str]:
    """Send the conversation to the model and yield the reply as it arrives.

    Args:
        messages: the system prompt and conversation, as a list of
            {"role": ..., "content": ...} dictionaries.
    Yields:
        Pieces of the doctor's reply text.
    """
    settings = get_settings()
    client = OpenAI(base_url=settings["base_url"], api_key=settings["api_key"])
    stream = client.chat.completions.create(
        model=settings["model"],
        messages=messages,
        max_tokens=MAX_REPLY_TOKENS,
        stream=True,
    )
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
