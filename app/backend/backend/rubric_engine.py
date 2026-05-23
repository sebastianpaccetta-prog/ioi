"""
rubric_engine.py

Deterministic rubric calculator.

Plain English:
The model extracts the relevant text.
Python applies the official scoring values from rubric_config.py.

So if the model sees:
"Patrick had a good 10% influence"

Python maps:
10% attribution -> A = 0.20

The score values like 0.20 and 0.05 are NOT hardcoded here.
They live in backend/rubric_config.py.
"""

import re
from dataclasses import dataclass
from typing import Any

from backend.models import ExtractionResult, ExtractedClaim
from backend.rubric_state import get_keyword_rules, get_numeric_bins


NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
}


MONTH_NAME_TO_NUMBER = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}


@dataclass
class RubricDecision:
    """
    One deterministic rubric decision.
    """

    variable: str
    score: float
    evidence: str
    reasoning: str


def _bin_matches(value: float, bin_rule: dict[str, Any]) -> bool:
    """
    Check whether a numeric value falls into a rubric bin.
    """

    min_value = bin_rule.get("min")
    max_value = bin_rule.get("max")

    min_inclusive = bin_rule.get("min_inclusive", True)
    max_inclusive = bin_rule.get("max_inclusive", True)

    if min_value is not None:
        if min_inclusive:
            if value < min_value:
                return False
        else:
            if value <= min_value:
                return False

    if max_value is not None:
        if max_inclusive:
            if value > max_value:
                return False
        else:
            if value >= max_value:
                return False

    return True


def _score_from_bins(value: float, bins: list[dict[str, Any]]) -> tuple[float, str] | None:
    """
    Convert a number into a rubric score using bins from rubric_config.py.

    Returns:
        score, label
    """

    for bin_rule in bins:
        if _bin_matches(value, bin_rule):
            return float(bin_rule["score"]), str(bin_rule["label"])

    return None


def _keyword_score_from_rules(text: str, rules: list[dict[str, Any]]) -> tuple[float, str, str] | None:
    """
    Score text using keyword rules from rubric_config.py.

    Returns:
        score, label, matched_keyword
    """

    lowered = text.lower()

    for rule in rules:
        for keyword in rule["keywords"]:
            if keyword.lower() in lowered:
                return float(rule["score"]), str(rule["label"]), keyword

    return None


def _combined_text_for_variable(claim: ExtractedClaim, variable: str, raw_attr: str) -> str:
    """
    Get the text used for deterministic rubric scoring.

    Important:
    Do NOT use metric_reasoning or extraction_notes here.

    Why:
    The model's explanation can contain rubric words like "documented",
    "documentation", "third-party", or "audited" while explaining why the
    score should actually be lower.

    Example bug:
    raw_evidence = "We ask them what they learned, but there hasn't been much."
    model_reasoning = "Self-report alone is E=0.25 unless there is documentation."

    If the keyword detector reads model_reasoning, it sees "documentation"
    and incorrectly assigns E=0.50.

    So deterministic scoring should use:
    1. raw extracted answer first
    2. metric_evidence only as fallback
    """

    raw_text = getattr(claim, raw_attr, "") or ""

    if raw_text.strip():
        return raw_text.strip()

    if claim.metric_evidence:
        evidence_text = claim.metric_evidence.get(variable, "") or ""
        return evidence_text.strip()

    return ""


def _extract_numbers(text: str) -> list[float]:
    """
    Extract digit numbers like 70, 3.5, 1,000.
    """

    if not text:
        return []

    matches = re.findall(r"\b\d+(?:,\d{3})*(?:\.\d+)?\b", text)

    values: list[float] = []

    for match in matches:
        try:
            values.append(float(match.replace(",", "")))
        except ValueError:
            continue

    return values


def _extract_number_words(text: str) -> list[float]:
    """
    Extract small number words like four, eight, ten.
    """

    if not text:
        return []

    lowered = text.lower()
    values: list[float] = []

    for word, value in NUMBER_WORDS.items():
        if re.search(rf"\b{word}\b", lowered):
            values.append(float(value))

    return values


def _extract_all_numbers(text: str) -> list[float]:
    """
    Extract digit numbers and number words.
    """

    return _extract_numbers(text) + _extract_number_words(text)


def _extract_percent(text: str) -> float | None:
    """
    Extract percentages like:
    - 10%
    - 10 percent
    - ten percent
    """

    if not text:
        return None

    lowered = text.lower()

    digit_patterns = [
        r"(\d+(?:\.\d+)?)\s*%",
        r"(\d+(?:\.\d+)?)\s*percent",
        r"(\d+(?:\.\d+)?)\s+per\s+cent",
    ]

    for pattern in digit_patterns:
        match = re.search(pattern, lowered)

        if match:
            return float(match.group(1))

    for word, value in NUMBER_WORDS.items():
        if re.search(rf"\b{word}\s*percent\b", lowered):
            return float(value)

        if re.search(rf"\b{word}\s+per\s+cent\b", lowered):
            return float(value)

    return None


def _extract_month_year_pairs(text: str) -> list[tuple[int, int]]:
    """
    Extract month/year pairs from text.

    Example:
    "November 2025 to March 2026"
    -> [(2025, 11), (2026, 3)]
    """

    lowered = text.lower()

    pattern = (
        r"\b("
        r"january|jan|february|feb|march|mar|april|apr|may|june|jun|"
        r"july|jul|august|aug|september|sep|sept|october|oct|"
        r"november|nov|december|dec"
        r")\s+(\d{4})\b"
    )

    matches = re.findall(pattern, lowered)

    pairs: list[tuple[int, int]] = []

    for month_text, year_text in matches:
        month_number = MONTH_NAME_TO_NUMBER[month_text]
        year_number = int(year_text)
        pairs.append((year_number, month_number))

    return pairs


def _month_difference(start: tuple[int, int], end: tuple[int, int]) -> int:
    """
    Calculate difference in months between two year/month pairs.
    """

    start_year, start_month = start
    end_year, end_month = end

    return abs((end_year - start_year) * 12 + (end_month - start_month))


def decide_beneficiaries(claim: ExtractedClaim) -> RubricDecision | None:
    """
    Determine B from beneficiary count.
    """

    text = _combined_text_for_variable(claim, "B", "raw_beneficiaries")

    pattern = (
        r"(?:around|about|roughly|approximately|somewhere around)?\s*"
        r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*"
        r"(?:people|students|individuals|participants|beneficiaries|attendees)"
    )

    matches = re.findall(pattern, text.lower())

    if matches:
        count = float(matches[-1].replace(",", ""))
    else:
        numbers = _extract_numbers(text)

        if not numbers:
            return None

        count = max(numbers)

    result = _score_from_bins(count, get_numeric_bins("B"))

    if result is None:
        return None

    score, label = result

    return RubricDecision(
        variable="B",
        score=score,
        evidence=text,
        reasoning=(
            f"Detected approximately {count:g} direct beneficiaries. "
            f"That falls in the rubric bin '{label}', so B = {score}."
        ),
    )


def decide_frequency(claim: ExtractedClaim) -> RubricDecision | None:
    """
    Determine F from engagement count.
    """

    text = _combined_text_for_variable(claim, "F", "raw_frequency")
    lowered = text.lower()

    if "one-time" in lowered or "one time" in lowered or "single event" in lowered:
        count = 1.0
    else:
        range_match = re.search(
            r"(\d+(?:\.\d+)?)\s*or\s*(\d+(?:\.\d+)?).*?"
            r"(?:points of contact|touchpoints|times|sessions|meetings)",
            lowered,
        )

        if range_match:
            count = max(float(range_match.group(1)), float(range_match.group(2)))
        else:
            times_pattern = (
                r"(\d+(?:\.\d+)?)\s*(?:main\s+)?"
                r"(?:points of contact|touchpoints|times|sessions|meetings)"
            )

            matches = re.findall(times_pattern, lowered)

            if matches:
                count = max(float(match) for match in matches)
            else:
                numbers = _extract_all_numbers(lowered)
                reasonable_numbers = [number for number in numbers if 1 <= number <= 50]

                if not reasonable_numbers:
                    return None

                count = max(reasonable_numbers)

    result = _score_from_bins(count, get_numeric_bins("F"))

    if result is None:
        return None

    score, label = result

    return RubricDecision(
        variable="F",
        score=score,
        evidence=text,
        reasoning=(
            f"Detected approximately {count:g} engagement touchpoints. "
            f"That falls in the rubric bin '{label}', so F = {score}."
        ),
    )


def decide_stage(claim: ExtractedClaim) -> RubricDecision | None:
    """
    Determine S from lifecycle stage text.
    """

    text = _combined_text_for_variable(claim, "S", "raw_stage")
    result = _keyword_score_from_rules(text, get_keyword_rules("S"))

    if result is None:
        return None

    score, label, keyword = result

    return RubricDecision(
        variable="S",
        score=score,
        evidence=text,
        reasoning=(
            f"Detected stage keyword '{keyword}', which maps to '{label}'. "
            f"So S = {score}."
        ),
    )


def decide_time(claim: ExtractedClaim) -> RubricDecision | None:
    """
    Determine T from time-to-launch text.
    """

    text = _combined_text_for_variable(claim, "T", "raw_time_to_launch")
    lowered = text.lower()

    month_match = re.search(r"(\d+(?:\.\d+)?)\s*months?", lowered)

    if month_match:
        months = float(month_match.group(1))
    else:
        month_year_pairs = _extract_month_year_pairs(lowered)

        if len(month_year_pairs) >= 2:
            months = float(_month_difference(month_year_pairs[0], month_year_pairs[-1]))
        else:
            return None

    result = _score_from_bins(months, get_numeric_bins("T"))

    if result is None:
        return None

    score, label = result

    return RubricDecision(
        variable="T",
        score=score,
        evidence=text,
        reasoning=(
            f"Detected approximately {months:g} months to launch/current stage. "
            f"That falls in the rubric bin '{label}', so T = {score}."
        ),
    )


def decide_evidence(claim: ExtractedClaim) -> RubricDecision | None:
    """
    Determine E from evidence/proof text.

    This must be conservative.

    It should only score based on what the interviewee says they actually have:
    testimonials, attendance records, surveys, audits, external validation, etc.

    It should NOT upgrade because the model explanation mentions words like
    "documentation" while explaining the rubric.
    """

    text = _combined_text_for_variable(claim, "E", "raw_evidence")
    lowered = text.lower()

    # First catch explicit weak/no-evidence language.
    weak_or_none_phrases = [
        "not much",
        "hasn't been much",
        "haven't been much",
        "aren't really taking too much",
        "not collecting",
        "not tracking",
        "no tracking",
        "nothing formal",
        "no formal",
        "just asking",
        "ask them what they learned",
        "asked them what they learned",
    ]

    if any(phrase in lowered for phrase in weak_or_none_phrases):
        return RubricDecision(
            variable="E",
            score=0.25,
            evidence=text,
            reasoning=(
                "The transcript describes weak or mostly anecdotal evidence, "
                "such as asking participants what they learned, with little else collected. "
                "Under the evidence rubric, this maps to E = 0.25."
            ),
        )

    result = _keyword_score_from_rules(text, get_keyword_rules("E"))

    if result is None:
        return None

    score, label, keyword = result

    return RubricDecision(
        variable="E",
        score=score,
        evidence=text,
        reasoning=(
            f"Detected evidence keyword '{keyword}' in the raw evidence answer, "
            f"which maps to '{label}'. So E = {score}."
        ),
    )


def decide_attribution(claim: ExtractedClaim) -> RubricDecision | None:
    """
    Determine A from attribution percentage.
    """

    text = _combined_text_for_variable(claim, "A", "raw_attribution")
    percent = _extract_percent(text)

    if percent is None:
        return None

    result = _score_from_bins(percent, get_numeric_bins("A"))

    if result is None:
        return None

    score, label = result

    return RubricDecision(
        variable="A",
        score=score,
        evidence=text,
        reasoning=(
            f"Detected {percent:g}% attribution to Wisdom Council. "
            f"That falls in the rubric bin '{label}', so A = {score}."
        ),
    )


def decide_probability(claim: ExtractedClaim) -> RubricDecision | None:
    """
    Determine P from 1-10 confidence score.
    """

    text = _combined_text_for_variable(claim, "P", "raw_probability")
    lowered = text.lower()

    out_of_ten_pattern = r"(\d+(?:\.\d+)?)\s*(?:/|out of)\s*10"
    matches = re.findall(out_of_ten_pattern, lowered)

    if matches:
        value = float(matches[-1])
    else:
        numbers = _extract_all_numbers(lowered)
        reasonable_numbers = [number for number in numbers if 1 <= number <= 10]

        if not reasonable_numbers:
            return None

        value = reasonable_numbers[-1]

    result = _score_from_bins(value, get_numeric_bins("P"))

    if result is None:
        return None

    score, label = result

    return RubricDecision(
        variable="P",
        score=score,
        evidence=text,
        reasoning=(
            f"Detected confidence of {value:g} out of 10. "
            f"That falls in the rubric bin '{label}', so P = {score}."
        ),
    )


def apply_decision_to_claim(claim: ExtractedClaim, decision: RubricDecision) -> None:
    """
    Apply one deterministic decision to the claim object.
    """

    if decision.variable == "B":
        claim.beneficiaries_score_B = decision.score
    elif decision.variable == "F":
        claim.frequency_score_F = decision.score
    elif decision.variable == "S":
        claim.stage_score_S = decision.score
    elif decision.variable == "T":
        claim.time_score_T = decision.score
    elif decision.variable == "E":
        claim.evidence_score_E = decision.score
    elif decision.variable == "A":
        claim.attribution_score_A = decision.score
    elif decision.variable == "P":
        claim.probability_score_P = decision.score

    claim.metric_evidence[decision.variable] = decision.evidence
    claim.metric_reasoning[decision.variable] = decision.reasoning


def apply_rubric_engine_to_claim(claim: ExtractedClaim) -> ExtractedClaim:
    """
    Recalculate rubric-based variables from extracted text.

    Important:
    D is intentionally not recalculated here because you want D constant.
    D is handled in backend/scoring.py through controls.density_default.
    """

    decisions = [
        decide_beneficiaries(claim),
        decide_frequency(claim),
        decide_stage(claim),
        decide_time(claim),
        decide_evidence(claim),
        decide_attribution(claim),
        decide_probability(claim),
    ]

    for decision in decisions:
        if decision is not None:
            apply_decision_to_claim(claim, decision)

    return claim


def apply_rubric_engine(extraction: ExtractionResult) -> ExtractionResult:
    """
    Apply deterministic rubric scoring to every extracted claim.
    """

    for claim in extraction.claims:
        apply_rubric_engine_to_claim(claim)

    return extraction