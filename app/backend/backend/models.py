"""
models.py

This file defines the exact data shapes used by the backend.

Plain English:
Think of this as the contract for the pipeline.

Claude is not allowed to just return random prose.
It needs to return structured data that matches these models.

The most important objects are:

1. ScoringControls
   These are your "knobs" at the top of the calculator.

2. ExtractedClaim
   This is one claim pulled from the transcript.

3. ScoredClaim
   This is one claim after the calculator computes Mass, Velocity, etc.

4. PipelineResult
   This is the full result for the transcript.
"""

from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator


EvidenceStrictness = Literal["lenient", "normal", "strict"]
AttributionStrictness = Literal["lenient", "normal", "strict"]
VelocityFormulaMode = Literal["divide_by_time_score", "multiply_by_time_score"]


class ScoringControls(BaseModel):
    """
    The "knob section" of the backend.

    These fields are meant to become the top controls in the future website.

    Example:
    If you want evidence/attribution to matter more, increase credibility_weight.
    If you want speed to matter less, lower velocity_weight.
    """

    mass_weight: float = Field(
        default=1.0,
        ge=0.0,
        description="Weight on Mass = B * F * D.",
    )

    velocity_weight: float = Field(
        default=1.0,
        ge=0.0,
        description="Weight on Velocity.",
    )

    credibility_weight: float = Field(
        default=1.0,
        ge=0.0,
        description="Weight on Causal Credibility = sqrt(E * A).",
    )

    probability_weight: float = Field(
        default=1.0,
        ge=0.0,
        description="Weight on realization probability P.",
    )

    velocity_cap: float = Field(
        default=1.5,
        gt=0.0,
        description="Maximum allowed velocity score.",
    )

    density_default: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Default D value when not using depth as density.",
    )

    use_depth_as_density: bool = Field(
        default=False,
        description=(
            "If true, use the interviewee's depth answer to estimate D. "
            "If false, always use density_default."
        ),
    )

    alignment_multiplier: float = Field(
        default=1.0,
        ge=0.0,
        description=(
            "Mission alignment multiplier. In the MVP image this is 1.00 "
            "and not included in scoring, but this lets you use it later."
        ),
    )

    evidence_strictness: EvidenceStrictness = Field(
        default="normal",
        description="How skeptical the extractor should be about evidence claims.",
    )

    attribution_strictness: AttributionStrictness = Field(
        default="normal",
        description="How skeptical the extractor should be about attribution to Wisdom Council.",
    )

    confidence_threshold: float = Field(
        default=0.70,
        ge=0.0,
        le=1.0,
        description=(
            "Claims below this extraction confidence should be reviewed manually."
        ),
    )

    velocity_formula_mode: VelocityFormulaMode = Field(
        default="divide_by_time_score",
        description=(
            "Use divide_by_time_score to match the image formula S/T. "
            "Use multiply_by_time_score if you later decide faster time should directly increase velocity."
        ),
    )


class ExtractedClaim(BaseModel):
    """
    One impact claim extracted from the transcript.

    Plain English:
    This stores one claim Claude found in the transcript.

    Example:
    "The interviewee launched a case competition that reached 70 students."

    Then Claude assigns the IOI variables:
    B, F, D, S, T, E, A, P.

    It also stores:
    - the transcript text Claude used
    - why Claude assigned each score
    - confidence level
    - missing information
    """

    claim_id: str = Field(
        description="Short stable ID, like claim_1.",
    )

    claim_summary: str = Field(
        description="One sentence summary of the impact claim.",
    )

    # Raw human-readable extracted answers.
    raw_beneficiaries: str = Field(default="")
    raw_frequency: str = Field(default="")
    raw_depth: str = Field(default="")
    raw_stage: str = Field(default="")
    raw_time_to_launch: str = Field(default="")
    raw_evidence: str = Field(default="")
    raw_attribution: str = Field(default="")
    raw_probability: str = Field(default="")
    raw_alignment: str = Field(default="")

    # Numeric IOI variables.
    beneficiaries_score_B: float = Field(ge=0.0, le=1.0)
    frequency_score_F: float = Field(ge=0.0, le=1.0)
    density_score_D: float = Field(ge=0.0, le=1.0)
    stage_score_S: float = Field(ge=0.0, le=1.0)

    # T can be 1.20 based on the rubric.
    time_score_T: float = Field(ge=0.0, le=1.20)

    evidence_score_E: float = Field(ge=0.0, le=1.0)
    attribution_score_A: float = Field(ge=0.0, le=1.0)
    probability_score_P: float = Field(ge=0.0, le=1.0)

    # These two are what make the Excel show:
    # variable, number assigned by Claude, and why.
    metric_evidence: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Evidence text for each variable. Keys should be B, F, D, S, T, E, A, P. "
            "Values should be the transcript text Claude used."
        ),
    )

    metric_reasoning: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Plain-English reason for each variable score. "
            "Keys should be B, F, D, S, T, E, A, P."
        ),
    )

    supporting_quotes: list[str] = Field(
        default_factory=list,
        description="Direct short quotes from the transcript supporting the score.",
    )

    missing_information: list[str] = Field(
        default_factory=list,
        description="What the interview failed to establish.",
    )

    confidence: float = Field(
        default=0.70,
        ge=0.0,
        le=1.0,
        description="Claude's confidence that the extraction is accurate.",
    )

    extraction_notes: str = Field(
        default="",
        description="Plain-English notes explaining scoring decisions.",
    )

    @field_validator("claim_id")
    @classmethod
    def clean_claim_id(cls, value: str) -> str:
        """
        Make claim IDs safer for Excel and downstream use.
        """
        return value.strip().replace(" ", "_").lower()


class ScoredClaim(BaseModel):
    """
    One claim after the IOI formula has been calculated.
    """

    extracted: ExtractedClaim

    mass: float
    velocity: float
    causal_credibility: float
    probability: float
    ioi_score: float

    needs_manual_review: bool

    formula_used: str


class NoClaimsExplanation(BaseModel):
    """Structured explanation shown when no IOI claim was extracted."""

    summary: str = Field(default="", description="One-line headline answer.")
    topic: str = Field(
        default="",
        description="One sentence describing what the transcript actually discusses.",
    )
    missing: list[str] = Field(
        default_factory=list,
        description="Bullet list of specific things missing for a scorable IOI claim.",
    )


class ExtractionResult(BaseModel):
    """
    Raw extraction result before scoring.
    """

    interviewee_name: str = ""
    source_name: str = ""
    claims: list[ExtractedClaim] = Field(default_factory=list)
    no_claims_reason: str = Field(
        default="",
        description=(
            "When claims is empty, plain-English explanation of why no impact "
            "claim was detected in the transcript."
        ),
    )


class PipelineResult(BaseModel):
    """
    Final full pipeline result.

    This is what the CLI prints and what the API returns.
    """

    interviewee_name: str
    source_name: str
    created_at: datetime
    controls: ScoringControls
    scored_claims: list[ScoredClaim]

    total_ioi_score: float
    average_ioi_score: float
    average_extraction_confidence: float

    excel_path: Path | None = None

    no_claims_reason: str = ""
    no_claims_explanation: NoClaimsExplanation | None = None