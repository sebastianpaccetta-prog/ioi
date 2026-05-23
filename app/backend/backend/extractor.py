"""
extractor.py

This file contains the LLM extractors.

You now have three extraction modes:

1. Claude
   Uses Anthropic API.
   Best quality, but needs a valid API key.

2. Ollama
   Uses local Ollama at http://localhost:11434.
   Free/local, good for testing.
   Default model: llama3.1:8b.

3. Mock
   Fake hardcoded extraction.
   Best for debugging the pipeline without any model.
"""

import json
from typing import Any

import anthropic
import requests
from pydantic import ValidationError

from backend.config import get_settings, looks_like_valid_anthropic_key
from backend.models import (
    ExtractedClaim,
    ExtractionResult,
    NoClaimsExplanation,
    ScoringControls,
)
from backend.prompt import SYSTEM_PROMPT, build_user_prompt


class ExtractionError(Exception):
    """
    Raised when extraction fails.
    """


def _extract_json_object(text: str) -> dict[str, Any]:
    """
    Parse model output as JSON.

    Models sometimes return extra text. This tries:
    1. direct JSON parse
    2. fallback parse from first { to last }
    """

    cleaned = text.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    first_brace = cleaned.find("{")
    last_brace = cleaned.rfind("}")

    if first_brace == -1 or last_brace == -1 or last_brace <= first_brace:
        raise ExtractionError(
            "Model did not return valid JSON, and no JSON object could be found."
        )

    possible_json = cleaned[first_brace : last_brace + 1]

    try:
        return json.loads(possible_json)
    except json.JSONDecodeError as exc:
        raise ExtractionError(f"Could not parse model JSON: {exc}") from exc


def extract_claims_with_claude(
    transcript: str,
    controls: ScoringControls,
    interviewee_name: str = "",
    source_name: str = "",
) -> ExtractionResult:
    """
    Extract IOI claims using Claude.

    This should only be used when a real Anthropic key is present.
    """

    settings = get_settings()

    if not looks_like_valid_anthropic_key(settings.anthropic_api_key):
        raise ExtractionError(
            "Claude was requested, but ANTHROPIC_API_KEY is missing or does not look valid. "
            "Use --llm ollama or fix .env."
        )

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    user_prompt = build_user_prompt(
        transcript=transcript,
        interviewee_name=interviewee_name,
        source_name=source_name,
        evidence_strictness=controls.evidence_strictness,
        attribution_strictness=controls.attribution_strictness,
        use_depth_as_density=controls.use_depth_as_density,
    )

    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=5000,
            temperature=0,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": user_prompt,
                }
            ],
        )
    except Exception as exc:
        raise ExtractionError(f"Claude API call failed: {exc}") from exc

    response_text_parts: list[str] = []

    for block in response.content:
        if hasattr(block, "text"):
            response_text_parts.append(block.text)

    response_text = "\n".join(response_text_parts).strip()

    if not response_text:
        raise ExtractionError("Claude returned an empty response.")

    raw_json = _extract_json_object(response_text)

    try:
        return ExtractionResult.model_validate(raw_json)
    except ValidationError as exc:
        raise ExtractionError(f"Claude JSON did not match expected schema: {exc}") from exc


def extract_claims_with_ollama(
    transcript: str,
    controls: ScoringControls,
    interviewee_name: str = "",
    source_name: str = "",
) -> ExtractionResult:
    """
    Extract IOI claims using local Ollama.

    Default:
    - URL: http://localhost:11434
    - Model: llama3.1:8b

    This does not use Claude credits.
    The transcript stays local if Ollama is running locally.
    """

    settings = get_settings()

    user_prompt = build_user_prompt(
        transcript=transcript,
        interviewee_name=interviewee_name,
        source_name=source_name,
        evidence_strictness=controls.evidence_strictness,
        attribution_strictness=controls.attribution_strictness,
        use_depth_as_density=controls.use_depth_as_density,
    )

    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"

    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
        },
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
    }

    try:
        response = requests.post(url, json=payload, timeout=300)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ExtractionError(
            "Ollama API call failed. Make sure Ollama is running and llama3.1:8b is installed. "
            f"Error: {exc}"
        ) from exc

    try:
        response_json = response.json()
    except ValueError as exc:
        raise ExtractionError(f"Ollama did not return valid JSON wrapper: {exc}") from exc

    try:
        response_text = response_json["message"]["content"]
    except KeyError as exc:
        raise ExtractionError(
            f"Ollama response did not contain message.content. Full response: {response_json}"
        ) from exc

    raw_json = _extract_json_object(response_text)

    try:
        return ExtractionResult.model_validate(raw_json)
    except ValidationError as exc:
        raise ExtractionError(f"Ollama JSON did not match expected schema: {exc}") from exc


_NO_CLAIMS_SYSTEM_PROMPT = (
    "You are an impact evaluation analyst. The user will give you an interview "
    "transcript that another model already determined contains no scorable IOI "
    "impact claim. Your job is to read the transcript and explain, in 2 to 4 "
    "sentences of plain English, the SPECIFIC reason no impact claim could be "
    "extracted. Quote or paraphrase actual content from the transcript. "
    "Mention what the speaker actually talked about (topics, themes, "
    "questions, anecdotes), and what was missing that would be required for "
    "a scorable claim (e.g. no concrete initiative, no beneficiaries named, "
    "no outcome described, no Wisdom Council attribution, only feelings or "
    "plans, etc.). Do NOT use hedging words like 'likely' or 'probably'. "
    "Return plain text only — no JSON, no markdown, no preamble."
)


def _build_no_claims_user_prompt(transcript: str) -> str:
    return (
        "Transcript:\n\"\"\"\n"
        f"{transcript}\n"
        "\"\"\"\n\n"
        "Explain specifically why this transcript contains no scorable IOI "
        "impact claim. Reference actual content from the transcript above."
    )


def explain_no_claims_with_claude(transcript: str) -> str:
    """Second-pass Claude call to produce a transcript-specific reason."""
    settings = get_settings()
    if not looks_like_valid_anthropic_key(settings.anthropic_api_key):
        return ""

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=400,
            temperature=0,
            system=_NO_CLAIMS_SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": _build_no_claims_user_prompt(transcript)}
            ],
        )
    except Exception:
        return ""

    parts: list[str] = []
    for block in response.content:
        if hasattr(block, "text"):
            parts.append(block.text)
    return "\n".join(parts).strip()


def explain_no_claims_with_ollama(transcript: str) -> str:
    """Second-pass local Ollama call to produce a transcript-specific reason."""
    settings = get_settings()
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "options": {"temperature": 0},
        "messages": [
            {"role": "system", "content": _NO_CLAIMS_SYSTEM_PROMPT},
            {"role": "user", "content": _build_no_claims_user_prompt(transcript)},
        ],
    }
    try:
        response = requests.post(url, json=payload, timeout=300)
        response.raise_for_status()
        data = response.json()
        return str(data.get("message", {}).get("content", "")).strip()
    except Exception:
        return ""


_NO_CLAIMS_STRUCTURED_SYSTEM_PROMPT = (
    "You are an impact evaluation analyst. The user gives you an interview "
    "transcript that another model determined contains no scorable IOI "
    "impact claim. Read the transcript and return ONLY valid JSON of the "
    "form:\n"
    "{\n"
    '  "summary": "1 sentence headline reason no claim was extracted, '
    "specific to this transcript.\",\n"
    '  "topic": "1-2 sentences describing what the transcript actually '
    'discusses, citing real content.",\n'
    '  "missing": ["3 to 5 short bullets, each naming one specific thing '
    'missing that would be required for a scorable IOI claim (concrete '
    'initiative, named beneficiaries, measurable outcome, attribution to '
    'Wisdom Council, evidence/proof, etc.)"]\n'
    "}\n"
    "Rules: be specific to the transcript content; do not use hedging "
    "words like 'likely' or 'probably'; bullets must be short (under 18 "
    "words each); no markdown; no preamble; JSON only."
)


def _structured_user_prompt(transcript: str) -> str:
    return (
        "Transcript:\n\"\"\"\n"
        f"{transcript}\n"
        "\"\"\"\n\n"
        "Return JSON describing why no IOI impact claim could be extracted."
    )


def _parse_no_claims_json(text: str) -> NoClaimsExplanation | None:
    if not text:
        return None
    try:
        raw = _extract_json_object(text)
    except ExtractionError:
        return None
    summary = str(raw.get("summary", "") or "").strip()
    topic = str(raw.get("topic", "") or "").strip()
    missing_raw = raw.get("missing", []) or []
    missing: list[str] = []
    if isinstance(missing_raw, list):
        for item in missing_raw:
            if item is None:
                continue
            s = str(item).strip().lstrip("-•* ").strip()
            if s:
                missing.append(s)
    if not summary and not topic and not missing:
        return None
    return NoClaimsExplanation(summary=summary, topic=topic, missing=missing)


def explain_no_claims_structured_with_claude(
    transcript: str,
) -> NoClaimsExplanation | None:
    settings = get_settings()
    if not looks_like_valid_anthropic_key(settings.anthropic_api_key):
        return None
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=600,
            temperature=0,
            system=_NO_CLAIMS_STRUCTURED_SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": _structured_user_prompt(transcript)}
            ],
        )
    except Exception:
        return None
    parts: list[str] = []
    for block in response.content:
        if hasattr(block, "text"):
            parts.append(block.text)
    return _parse_no_claims_json("\n".join(parts).strip())


def explain_no_claims_structured_with_ollama(
    transcript: str,
) -> NoClaimsExplanation | None:
    settings = get_settings()
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
        "messages": [
            {"role": "system", "content": _NO_CLAIMS_STRUCTURED_SYSTEM_PROMPT},
            {"role": "user", "content": _structured_user_prompt(transcript)},
        ],
    }
    try:
        response = requests.post(url, json=payload, timeout=300)
        response.raise_for_status()
        data = response.json()
        text = str(data.get("message", {}).get("content", "")).strip()
    except Exception:
        return None
    return _parse_no_claims_json(text)


def extract_claims_mock(
    transcript: str,
    interviewee_name: str = "",
    source_name: str = "",
) -> ExtractionResult:
    """
    Fake extractor for testing.

    This does not call Claude.
    This does not call Ollama.
    It just proves the backend pipeline and Excel export work.
    """

    claim = ExtractedClaim(
        claim_id="claim_1",
        claim_summary="Mock extracted initiative from transcript.",
        raw_beneficiaries="Mock: transcript appears to describe some direct beneficiaries.",
        raw_frequency="Mock: frequency not actually parsed.",
        raw_depth="Mock: depth not actually parsed.",
        raw_stage="Mock: stage not actually parsed.",
        raw_time_to_launch="Mock: time not actually parsed.",
        raw_evidence="Mock: evidence not actually parsed.",
        raw_attribution="Mock: attribution not actually parsed.",
        raw_probability="Mock: probability not actually parsed.",
        raw_alignment="Mock: alignment not actually parsed.",
        beneficiaries_score_B=0.60,
        frequency_score_F=0.60,
        density_score_D=1.00,
        stage_score_S=0.50,
        time_score_T=1.00,
        evidence_score_E=0.25,
        attribution_score_A=0.50,
        probability_score_P=0.70,
        metric_evidence={
            "B": "Mock evidence for beneficiaries.",
            "F": "Mock evidence for frequency.",
            "D": "Mock evidence for density/depth.",
            "S": "Mock evidence for stage.",
            "T": "Mock evidence for time to launch.",
            "E": "Mock evidence for evidence quality.",
            "A": "Mock evidence for attribution.",
            "P": "Mock evidence for probability.",
        },
        metric_reasoning={
            "B": "Mock B score. This is not real model extraction.",
            "F": "Mock F score. This is not real model extraction.",
            "D": "Mock D score. This is not real model extraction.",
            "S": "Mock S score. This is not real model extraction.",
            "T": "Mock T score. This is not real model extraction.",
            "E": "Mock E score. This is not real model extraction.",
            "A": "Mock A score. This is not real model extraction.",
            "P": "Mock P score. This is not real model extraction.",
        },
        supporting_quotes=[
            transcript[:200].replace("\n", " ").strip()
            if transcript.strip()
            else "No transcript text provided."
        ],
        missing_information=[
            "This was generated by the mock extractor, not Claude or Ollama."
        ],
        confidence=0.50,
        extraction_notes=(
            "Mock result for testing only. Do not use this as a real IOI score."
        ),
    )

    return ExtractionResult(
        interviewee_name=interviewee_name,
        source_name=source_name,
        claims=[claim],
    )