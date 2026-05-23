"""
config.py

Loads project settings from .env.

Plain English:
This file decides:
- where Excel files go
- what Claude model would be used
- what Ollama model would be used
- whether the Claude key even looks usable

Important:
This does NOT prove the Claude key is valid with Anthropic.
It only prevents obvious fake keys from being used accidentally.
"""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv(override=True)


@dataclass(frozen=True)
class Settings:
    """
    Project-wide settings.
    """

    anthropic_api_key: str | None
    anthropic_model: str
    default_output_dir: Path

    ollama_base_url: str
    ollama_model: str


def looks_like_valid_anthropic_key(api_key: str | None) -> bool:
    """
    Check whether a Claude API key looks real enough to try.

    This does NOT contact Anthropic.
    It only prevents obvious bad values like:
    - blank
    - placeholder text
    - random UUID/hash key
    - OpenAI-style keys

    Real Anthropic keys normally start with sk-ant.
    """

    if not api_key:
        return False

    key = api_key.strip()

    if not key:
        return False

    bad_fragments = [
        "your-key",
        "your_actual_key",
        "placeholder",
        "paste",
        "sk-ant-your",
    ]

    lowered = key.lower()

    if any(fragment in lowered for fragment in bad_fragments):
        return False

    return key.startswith("sk-ant")


def get_settings() -> Settings:
    """
    Load settings from .env.
    """

    api_key = os.getenv("ANTHROPIC_API_KEY")
    anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")

    output_dir = Path(os.getenv("DEFAULT_OUTPUT_DIR", "data/outputs"))
    output_dir.mkdir(parents=True, exist_ok=True)

    ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

    return Settings(
        anthropic_api_key=api_key,
        anthropic_model=anthropic_model,
        default_output_dir=output_dir,
        ollama_base_url=ollama_base_url,
        ollama_model=ollama_model,
    )