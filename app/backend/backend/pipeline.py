"""
pipeline.py

This file connects the whole backend.

Plain English:
This is the assembly line.

Transcript
→ extractor
→ scoring calculator
→ Excel export

Extractor choices:
- mock
- ollama
- claude
- auto

Default is auto:
- If a real-looking Claude key exists, use Claude.
- Otherwise, use Ollama.
"""

from datetime import datetime
from pathlib import Path

from backend.config import get_settings, looks_like_valid_anthropic_key
from backend.extractor import (
    explain_no_claims_structured_with_claude,
    explain_no_claims_structured_with_ollama,
    explain_no_claims_with_claude,
    explain_no_claims_with_ollama,
    extract_claims_mock,
    extract_claims_with_claude,
    extract_claims_with_ollama,
)
from backend.excel_export import export_pipeline_result_to_excel
from backend.models import PipelineResult, ScoringControls
from backend.scoring import score_claims, summarize_scores
from backend.postprocess import postprocess_extraction

def choose_llm_provider(requested_provider: str) -> str:
    """
    Decide which LLM provider to use.

    requested_provider can be:
    - auto
    - ollama
    - claude

    Default behavior:
    - auto uses Claude only if the key looks real
    - otherwise auto uses Ollama
    """

    normalized = requested_provider.strip().lower()

    if normalized in ["ollama", "claude"]:
        return normalized

    if normalized != "auto":
        raise ValueError(f"Unknown llm_provider: {requested_provider}")

    settings = get_settings()

    if looks_like_valid_anthropic_key(settings.anthropic_api_key):
        return "claude"

    return "ollama"


def run_pipeline(
    transcript: str,
    interviewee_name: str = "",
    source_name: str = "",
    controls: ScoringControls | None = None,
    output_path: Path | None = None,
    export_excel: bool = True,
    use_mock_extractor: bool = False,
    llm_provider: str = "auto",
) -> PipelineResult:
    """
    Run the full IOI pipeline.

    Args:
        transcript:
            Interview transcript text.

        interviewee_name:
            Optional interviewee name.

        source_name:
            Optional file/source label.

        controls:
            Scoring controls.

        output_path:
            Where to save Excel.

        export_excel:
            Whether to create Excel output.

        use_mock_extractor:
            If true, use fake local mock extraction.

        llm_provider:
            auto, ollama, or claude.

            auto:
            Uses Claude only if ANTHROPIC_API_KEY looks real.
            Otherwise uses Ollama.
    """

    if not transcript.strip():
        raise ValueError("Transcript is empty.")

    settings = get_settings()
    controls = controls or ScoringControls()

    if use_mock_extractor:
        actual_provider = "mock"
        extraction = extract_claims_mock(
            transcript=transcript,
            interviewee_name=interviewee_name,
            source_name=source_name,
        )
    else:
        actual_provider = choose_llm_provider(llm_provider)

        if actual_provider == "ollama":
            extraction = extract_claims_with_ollama(
                transcript=transcript,
                controls=controls,
                interviewee_name=interviewee_name,
                source_name=source_name,
            )
        elif actual_provider == "claude":
            extraction = extract_claims_with_claude(
                transcript=transcript,
                controls=controls,
                interviewee_name=interviewee_name,
                source_name=source_name,
            )
        else:
            raise ValueError(f"Unknown provider after selection: {actual_provider}")
    extraction = postprocess_extraction(extraction)

    no_claims_reason = (extraction.no_claims_reason or "").strip()
    no_claims_explanation = None
    if not extraction.claims:
        # Second focused LLM call returns structured JSON so the UI can
        # render topic + missing-bullets instead of a wall of prose.
        if actual_provider == "claude":
            no_claims_explanation = explain_no_claims_structured_with_claude(
                transcript
            )
        elif actual_provider == "ollama":
            no_claims_explanation = explain_no_claims_structured_with_ollama(
                transcript
            )

        if no_claims_explanation and no_claims_explanation.summary:
            no_claims_reason = no_claims_explanation.summary
        elif not no_claims_reason:
            # Structured call failed — fall back to free-text explainer.
            if actual_provider == "claude":
                no_claims_reason = explain_no_claims_with_claude(transcript)
            elif actual_provider == "ollama":
                no_claims_reason = explain_no_claims_with_ollama(transcript)
        if not no_claims_reason and not no_claims_explanation:
            no_claims_reason = (
                "The model found no scorable IOI impact claim in this "
                "transcript and did not return an explanation."
            )

    # Force D to be constant everywhere after model extraction.
    # This makes terminal JSON, Excel export, and scoring.py all agree.
    for claim in extraction.claims:
        claim.density_score_D = controls.density_default
        claim.metric_evidence["D"] = (
            "D is configured as a constant and is not extracted from the transcript."
        )
        claim.metric_reasoning["D"] = (
            f"D is held constant at {controls.density_default}. "
            "Depth may still be discussed qualitatively, but it does not change the D variable."
        )

    scored_claims = score_claims(extraction.claims, controls)

    total_ioi_score, average_ioi_score, average_confidence = summarize_scores(
        scored_claims
    )

    final_interviewee_name = extraction.interviewee_name or interviewee_name
    final_source_name = extraction.source_name or source_name

    result = PipelineResult(
        interviewee_name=final_interviewee_name,
        source_name=final_source_name,
        created_at=datetime.now(),
        controls=controls,
        scored_claims=scored_claims,
        total_ioi_score=total_ioi_score,
        average_ioi_score=average_ioi_score,
        average_extraction_confidence=average_confidence,
        excel_path=None,
        no_claims_reason=no_claims_reason if not scored_claims else "",
        no_claims_explanation=no_claims_explanation if not scored_claims else None,
    )

    if not scored_claims:
        print(
            "\nNo claims detected in transcript. Reason: "
            + (result.no_claims_reason or "(no reason provided)")
        )

    if export_excel:
        if output_path is None:
            safe_source = final_source_name or "ioi_result"
            safe_source = safe_source.replace(" ", "_").replace("/", "_").replace("\\", "_")
            output_path = settings.default_output_dir / f"{safe_source}_{actual_provider}.xlsx"

        saved_path = export_pipeline_result_to_excel(result, output_path)
        result.excel_path = saved_path

    print(f"\nLLM provider used: {actual_provider}")

    return result