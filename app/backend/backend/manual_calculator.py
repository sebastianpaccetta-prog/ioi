"""
manual_calculator.py

Standalone IOI calculator.

Plain English:
This file lets someone manually enter the IOI variables without using Claude.

Use this when:
- You already know B, F, D, S, T, E, A, P.
- You want to test the formula by itself.
- A coworker wants a basic calculator before the transcript extractor is ready.
- You want to export a manually scored claim to Excel.

Example:

python -m backend.manual_calculator --B 0.6 --F 0.6 --D 0.8 --S 0.75 --T 1.0 --E 0.5 --A 0.8 --P 0.7 --out data/outputs/manual_test.xlsx

Variables:
B = beneficiaries score
F = frequency score
D = density / depth score
S = stage score
T = time score
E = evidence score
A = attribution score
P = probability score
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

from backend.models import ExtractedClaim, PipelineResult, ScoringControls
from backend.scoring import calculate_scored_claim
from backend.excel_export import export_pipeline_result_to_excel


def build_parser() -> argparse.ArgumentParser:
    """
    Build the terminal argument parser.

    This tells Python what command-line inputs are allowed.
    """

    parser = argparse.ArgumentParser(
        description="Standalone Wisdom for Humanity IOI calculator."
    )

    # Core IOI variables.
    parser.add_argument("--B", type=float, required=True, help="Beneficiaries score.")
    parser.add_argument("--F", type=float, required=True, help="Frequency score.")
    parser.add_argument("--D", type=float, required=True, help="Density / depth score.")
    parser.add_argument("--S", type=float, required=True, help="Stage score.")
    parser.add_argument("--T", type=float, required=True, help="Time score.")
    parser.add_argument("--E", type=float, required=True, help="Evidence score.")
    parser.add_argument("--A", type=float, required=True, help="Attribution score.")
    parser.add_argument("--P", type=float, required=True, help="Probability score.")

    # Human-readable metadata.
    parser.add_argument(
        "--claim-summary",
        type=str,
        default="Manually scored IOI claim.",
        help="Short description of the claim being scored.",
    )

    parser.add_argument(
        "--interviewee",
        type=str,
        default="Manual Entry",
        help="Name of interviewee or person/project being scored.",
    )

    parser.add_argument(
        "--source",
        type=str,
        default="manual_calculator",
        help="Source label for the score.",
    )

    parser.add_argument(
        "--notes",
        type=str,
        default="Manually entered variables.",
        help="Optional scoring notes.",
    )

    # Output.
    parser.add_argument(
        "--out",
        type=str,
        default="",
        help="Optional Excel output path, e.g. data/outputs/manual_result.xlsx.",
    )

    parser.add_argument(
        "--no-excel",
        action="store_true",
        help="Calculate only; do not export Excel.",
    )

    # Same top-panel controls as the main pipeline.
    parser.add_argument("--mass-weight", type=float, default=1.0)
    parser.add_argument("--velocity-weight", type=float, default=1.0)
    parser.add_argument("--credibility-weight", type=float, default=1.0)
    parser.add_argument("--probability-weight", type=float, default=1.0)
    parser.add_argument("--velocity-cap", type=float, default=1.5)
    parser.add_argument("--alignment-multiplier", type=float, default=1.0)

    parser.add_argument(
        "--velocity-formula-mode",
        choices=["divide_by_time_score", "multiply_by_time_score"],
        default="divide_by_time_score",
        help="divide_by_time_score matches the image formula S/T. multiply_by_time_score uses S*T.",
    )

    return parser


def validate_score(name: str, value: float, min_value: float, max_value: float) -> None:
    """
    Make sure a manually entered score is inside the legal range.

    Args:
        name:
            Variable name, like B or T.

        value:
            User-entered number.

        min_value:
            Lowest allowed value.

        max_value:
            Highest allowed value.
    """

    if value < min_value or value > max_value:
        raise ValueError(
            f"{name} must be between {min_value} and {max_value}. You entered {value}."
        )


def main() -> None:
    """
    Run the standalone calculator.
    """

    parser = build_parser()
    args = parser.parse_args()

    # Validate the variable ranges.
    validate_score("B", args.B, 0.0, 1.0)
    validate_score("F", args.F, 0.0, 1.0)
    validate_score("D", args.D, 0.0, 1.0)
    validate_score("S", args.S, 0.0, 1.0)

    # T can go to 1.20 because the rubric gives <3 months a 1.20.
    validate_score("T", args.T, 0.0, 1.20)

    validate_score("E", args.E, 0.0, 1.0)
    validate_score("A", args.A, 0.0, 1.0)
    validate_score("P", args.P, 0.0, 1.0)

    controls = ScoringControls(
        mass_weight=args.mass_weight,
        velocity_weight=args.velocity_weight,
        credibility_weight=args.credibility_weight,
        probability_weight=args.probability_weight,
        velocity_cap=args.velocity_cap,
        use_depth_as_density=True,
        alignment_multiplier=args.alignment_multiplier,
        velocity_formula_mode=args.velocity_formula_mode,
    )

    # We wrap the manually entered values inside ExtractedClaim because the
    # existing scoring and Excel code already expects that shape.
    manual_claim = ExtractedClaim(
        claim_id="manual_claim_1",
        claim_summary=args.claim_summary,
        raw_beneficiaries=f"Manual B = {args.B}",
        raw_frequency=f"Manual F = {args.F}",
        raw_depth=f"Manual D = {args.D}",
        raw_stage=f"Manual S = {args.S}",
        raw_time_to_launch=f"Manual T = {args.T}",
        raw_evidence=f"Manual E = {args.E}",
        raw_attribution=f"Manual A = {args.A}",
        raw_probability=f"Manual P = {args.P}",
        raw_alignment=f"Manual alignment multiplier = {args.alignment_multiplier}",
        beneficiaries_score_B=args.B,
        frequency_score_F=args.F,
        density_score_D=args.D,
        stage_score_S=args.S,
        time_score_T=args.T,
        evidence_score_E=args.E,
        attribution_score_A=args.A,
        probability_score_P=args.P,
        supporting_quotes=[],
        missing_information=[],
        confidence=1.0,
        extraction_notes=args.notes,
    )

    scored_claim = calculate_scored_claim(manual_claim, controls)

    result = PipelineResult(
        interviewee_name=args.interviewee,
        source_name=args.source,
        created_at=datetime.now(),
        controls=controls,
        scored_claims=[scored_claim],
        total_ioi_score=scored_claim.ioi_score,
        average_ioi_score=scored_claim.ioi_score,
        average_extraction_confidence=1.0,
        excel_path=None,
    )

    if not args.no_excel:
        if args.out:
            output_path = Path(args.out)
        else:
            output_path = Path("data/outputs/manual_result.xlsx")

        saved_path = export_pipeline_result_to_excel(result, output_path)
        result.excel_path = saved_path

    print("\n=== MANUAL IOI CALCULATION COMPLETE ===")
    print(f"Claim: {args.claim_summary}")
    print(f"Mass = {scored_claim.mass}")
    print(f"Velocity = {scored_claim.velocity}")
    print(f"Causal Credibility = {scored_claim.causal_credibility}")
    print(f"Probability = {scored_claim.probability}")
    print(f"Final IOI Score = {scored_claim.ioi_score}")

    if result.excel_path:
        print(f"Excel exported to: {result.excel_path}")

    print("\nFull JSON:")
    print(json.dumps(result.model_dump(mode="json"), indent=2, default=str))


if __name__ == "__main__":
    main()