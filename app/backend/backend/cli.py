"""
cli.py

This file lets you run the backend from the terminal.

Plain English:
This is for you right now in VS Code.

Examples:

1. Run with a transcript file:

    python -m backend.cli --file data/transcripts/sample_interview.txt --out data/outputs/result.xlsx

2. Run by pasting text into terminal:

    python -m backend.cli --stdin --out data/outputs/result.xlsx

3. Run without Claude, just to test the pipeline:

    python -m backend.cli --file data/transcripts/sample_interview.txt --mock --out data/outputs/mock.xlsx

4. Change scoring controls:

    python -m backend.cli --file data/transcripts/sample_interview.txt --mass-weight 1.2 --credibility-weight 1.5
"""

import argparse
import json
import sys
from pathlib import Path

from backend.models import ScoringControls
from backend.pipeline import run_pipeline


def _read_text_file_with_fallback(transcript_path: Path) -> str:
    """
    Read a transcript text file even if it was not saved as UTF-8.

    Plain English:
    Word sometimes saves .txt files using Windows encoding instead of UTF-8.
    This tries a few common encodings until one works.
    """

    encodings_to_try = [
        "utf-8",
        "utf-8-sig",
        "cp1252",
        "latin-1",
    ]

    for encoding in encodings_to_try:
        try:
            return transcript_path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError(
        f"Could not read transcript file with any supported encoding: {transcript_path}"
    )


def _read_transcript_from_args(args: argparse.Namespace) -> tuple[str, str]:
    """
    Read transcript based on CLI args.

    Supports:
    - --file path/to/transcript.txt
    - --text "transcript here"
    - --stdin for pasted terminal input
    """

    if args.file:
        transcript_path = Path(args.file)

        if not transcript_path.exists():
            raise FileNotFoundError(f"Transcript file not found: {transcript_path}")

        transcript_text = _read_text_file_with_fallback(transcript_path)

        return transcript_text, transcript_path.name

    if args.text:
        return args.text, "terminal_text"

    if args.stdin:
        print("Paste transcript below. On Windows PowerShell, press Ctrl+Z then Enter when done.")
        transcript = sys.stdin.read()
        return transcript, "stdin_transcript"

    raise ValueError("You must provide --file, --text, or --stdin.")


def build_parser() -> argparse.ArgumentParser:
    """
    Build CLI argument parser.
    """

    parser = argparse.ArgumentParser(
        description="Wisdom for Humanity IOI transcript scoring backend."
    )

    input_group = parser.add_mutually_exclusive_group(required=True)

    input_group.add_argument(
        "--file",
        type=str,
        help="Path to transcript .txt file.",
    )

    input_group.add_argument(
        "--text",
        type=str,
        help="Transcript text directly in the command.",
    )

    input_group.add_argument(
        "--stdin",
        action="store_true",
        help="Paste transcript into the terminal.",
    )

    parser.add_argument(
        "--interviewee",
        type=str,
        default="",
        help="Interviewee name.",
    )

    parser.add_argument(
        "--source",
        type=str,
        default="",
        help="Optional source label. Defaults to file name if using --file.",
    )

    parser.add_argument(
        "--out",
        type=str,
        default="",
        help="Output Excel path, e.g. data/outputs/result.xlsx.",
    )

    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use mock extractor instead of Claude or Ollama.",
    )

    parser.add_argument(
        "--llm",
        choices=["auto", "ollama", "claude"],
        default="auto",
        help=(
            "Which LLM provider to use when not using --mock. "
            "Default auto uses Claude only if a real-looking Anthropic key exists; "
            "otherwise it uses Ollama."
        ),
    )

    parser.add_argument(
        "--no-excel",
        action="store_true",
        help="Do not export Excel.",
    )

    # Scoring controls / top knobs.
    parser.add_argument("--mass-weight", type=float, default=1.0)
    parser.add_argument("--velocity-weight", type=float, default=1.0)
    parser.add_argument("--credibility-weight", type=float, default=1.0)
    parser.add_argument("--probability-weight", type=float, default=1.0)
    parser.add_argument("--velocity-cap", type=float, default=1.5)
    parser.add_argument("--density-default", type=float, default=1.0)
    parser.add_argument("--alignment-multiplier", type=float, default=1.0)
    parser.add_argument("--confidence-threshold", type=float, default=0.70)

    parser.add_argument(
        "--evidence-strictness",
        choices=["lenient", "normal", "strict"],
        default="normal",
    )

    parser.add_argument(
        "--attribution-strictness",
        choices=["lenient", "normal", "strict"],
        default="normal",
    )

    parser.add_argument(
        "--no-use-depth-as-density",
        dest="use_depth_as_density",
        action="store_false",
        help="Use D=density_default instead of estimating D from depth.",
    )

    parser.set_defaults(use_depth_as_density=False)

    parser.add_argument(
        "--velocity-formula-mode",
        choices=["divide_by_time_score", "multiply_by_time_score"],
        default="divide_by_time_score",
        help=(
            "divide_by_time_score matches image formula S/T. "
            "multiply_by_time_score uses S*T."
        ),
    )

    return parser


def main() -> None:
    """
    CLI entrypoint.
    """

    parser = build_parser()
    args = parser.parse_args()

    transcript, inferred_source = _read_transcript_from_args(args)

    source_name = args.source or inferred_source

    controls = ScoringControls(
        mass_weight=args.mass_weight,
        velocity_weight=args.velocity_weight,
        credibility_weight=args.credibility_weight,
        probability_weight=args.probability_weight,
        velocity_cap=args.velocity_cap,
        density_default=args.density_default,
        use_depth_as_density=args.use_depth_as_density,
        alignment_multiplier=args.alignment_multiplier,
        evidence_strictness=args.evidence_strictness,
        attribution_strictness=args.attribution_strictness,
        confidence_threshold=args.confidence_threshold,
        velocity_formula_mode=args.velocity_formula_mode,
    )

    output_path = Path(args.out) if args.out else None

    result = run_pipeline(
        transcript=transcript,
        interviewee_name=args.interviewee,
        source_name=source_name,
        controls=controls,
        output_path=output_path,
        export_excel=not args.no_excel,
        use_mock_extractor=args.mock,
        llm_provider=args.llm,
    )

    # Print useful terminal summary.
    print("\n=== IOI PIPELINE COMPLETE ===")
    print(f"Interviewee: {result.interviewee_name}")
    print(f"Source: {result.source_name}")
    print(f"Claims scored: {len(result.scored_claims)}")
    print(f"Total IOI score: {result.total_ioi_score}")
    print(f"Average IOI score: {result.average_ioi_score}")
    print(f"Average extraction confidence: {result.average_extraction_confidence}")

    if result.excel_path:
        print(f"Excel exported to: {result.excel_path}")

    print("\nClaim summaries:")
    for scored in result.scored_claims:
        claim = scored.extracted
        review_text = "YES" if scored.needs_manual_review else "NO"
        print(
            f"- {claim.claim_id}: IOI={scored.ioi_score}, "
            f"confidence={claim.confidence}, manual_review={review_text}"
        )
        print(f"  {claim.claim_summary}")

    # Also print JSON summary for easy debugging.
    print("\nJSON result preview:")
    print(
        json.dumps(
            result.model_dump(mode="json"),
            indent=2,
            default=str,
        )
    )


if __name__ == "__main__":
    main()