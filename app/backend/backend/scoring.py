"""
scoring.py

This file calculates the actual IOI score.

Plain English:
Claude pulls the variables.
This file does the math.

The base formula from your image is:

    IOI = (B × F × D) × min(1.50, S / T) × sqrt(E × A) × P

This backend adds the top control panel weights:

    IOI =
    (Mass ^ mass_weight)
    × (Velocity ^ velocity_weight)
    × (Credibility ^ credibility_weight)
    × (Probability ^ probability_weight)
    × alignment_multiplier

Where:
    Mass = B × F × D
    Velocity = min(velocity_cap, S / T)
    Credibility = sqrt(E × A)
    Probability = P
"""

import math

from backend.models import ExtractedClaim, ScoredClaim, ScoringControls


def calculate_scored_claim(
    claim: ExtractedClaim,
    controls: ScoringControls,
) -> ScoredClaim:
    """
    Calculate IOI score for one extracted claim.

    Args:
        claim:
            One claim with B, F, D, S, T, E, A, P.

        controls:
            The top "knob section" settings.

    Returns:
        ScoredClaim with mass, velocity, credibility, probability, IOI score.
    """

    B = claim.beneficiaries_score_B
    F = claim.frequency_score_F

    # If the control says not to use depth as density,
    # override Claude's extracted D with the default.
    #were making D default as 1 for now
    
    D = controls.density_default

    S = claim.stage_score_S
    T = claim.time_score_T
    E = claim.evidence_score_E
    A = claim.attribution_score_A
    P = claim.probability_score_P

    mass = B * F * D

    # Avoid division by zero.
    # If T is somehow zero, treat velocity as zero.
    if T <= 0:
        raw_velocity = 0.0
    elif controls.velocity_formula_mode == "divide_by_time_score":
        # This matches the formula in the graphic: S / T.
        raw_velocity = S / T
    else:
        # Optional alternate logic if later the team decides that
        # faster time should directly increase velocity.
        raw_velocity = S * T

    velocity = min(controls.velocity_cap, raw_velocity)

    # sqrt(E * A) reduces over-penalization while still requiring
    # evidence and attribution to both matter.
    causal_credibility = math.sqrt(E * A) if E > 0 and A > 0 else 0.0

    probability = P

    # Weighted formula.
    ioi_score = (
        (mass ** controls.mass_weight)
        * (velocity ** controls.velocity_weight)
        * (causal_credibility ** controls.credibility_weight)
        * (probability ** controls.probability_weight)
        * controls.alignment_multiplier
    )

    needs_manual_review = claim.confidence < controls.confidence_threshold

    formula_used = (
        "IOI = (B*F*D)^mass_weight "
        "* velocity^velocity_weight "
        "* sqrt(E*A)^credibility_weight "
        "* P^probability_weight "
        "* alignment_multiplier"
    )

    return ScoredClaim(
        extracted=claim,
        mass=round(mass, 6),
        velocity=round(velocity, 6),
        causal_credibility=round(causal_credibility, 6),
        probability=round(probability, 6),
        ioi_score=round(ioi_score, 6),
        needs_manual_review=needs_manual_review,
        formula_used=formula_used,
    )


def score_claims(
    claims: list[ExtractedClaim],
    controls: ScoringControls,
) -> list[ScoredClaim]:
    """
    Score a list of extracted claims.
    """

    return [calculate_scored_claim(claim, controls) for claim in claims]


def summarize_scores(scored_claims: list[ScoredClaim]) -> tuple[float, float, float]:
    """
    Calculate transcript-level summary numbers.

    Returns:
        total_ioi_score
        average_ioi_score
        average_extraction_confidence
    """

    if not scored_claims:
        return 0.0, 0.0, 0.0

    total = sum(claim.ioi_score for claim in scored_claims)
    average = total / len(scored_claims)

    confidence_total = sum(claim.extracted.confidence for claim in scored_claims)
    average_confidence = confidence_total / len(scored_claims)

    return (
        round(total, 6),
        round(average, 6),
        round(average_confidence, 6),
    )