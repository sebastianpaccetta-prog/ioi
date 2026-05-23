"""
check_setup.py

Checks local setup without calling Claude.

This file does not use Claude credits.
It only checks:
- Claude key shape
- Ollama settings
- output folder
"""

from backend.config import get_settings, looks_like_valid_anthropic_key


def mask_key(key: str | None) -> str:
    """
    Hide most of a key so it is safe to print.
    """

    if not key:
        return "MISSING"

    if len(key) <= 12:
        return "TOO_SHORT"

    return key[:8] + "..." + key[-4:]


def main() -> None:
    settings = get_settings()

    print("\n=== W4H SETUP CHECK ===")
    print(f"Claude API key: {mask_key(settings.anthropic_api_key)}")
    print(f"Claude key looks valid enough to try: {looks_like_valid_anthropic_key(settings.anthropic_api_key)}")
    print(f"Claude model: {settings.anthropic_model}")
    print(f"Ollama base URL: {settings.ollama_base_url}")
    print(f"Ollama model: {settings.ollama_model}")
    print(f"Output folder: {settings.default_output_dir}")

    if looks_like_valid_anthropic_key(settings.anthropic_api_key):
        print("\nDefault provider in --llm auto: Claude")
    else:
        print("\nDefault provider in --llm auto: Ollama")
        print("Claude will not be called unless you force --llm claude.")

    print("\nThis setup check did not call Claude or Ollama.")


if __name__ == "__main__":
    main()