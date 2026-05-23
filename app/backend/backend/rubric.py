"""
rubric.py

Builds rubric text for the model prompt.

Important:
The actual score values come from backend/rubric_config.py.

So if you change A = 0.20 in rubric_config.py,
the prompt shown to Ollama/Claude updates too.
"""

from backend.rubric_config import (
    ATTRIBUTION_PERCENT_BINS,
    BENEFICIARY_BINS,
    EVIDENCE_KEYWORD_RULES,
    FREQUENCY_BINS,
    PROBABILITY_10_POINT_BINS,
    STAGE_KEYWORD_RULES,
    TIME_MONTH_BINS,
)


def _format_numeric_bins(title: str, description: str, bins: list[dict]) -> str:
    """
    Format a numeric rubric bin list into readable prompt text.
    """

    lines = [title, description]

    for bin_rule in bins:
        lines.append(f"{bin_rule['label']} => {bin_rule['score']}")

    return "\n".join(lines)


def _format_keyword_rules(title: str, description: str, rules: list[dict]) -> str:
    """
    Format keyword rules into readable prompt text.
    """

    lines = [title, description]

    for rule in rules:
        lines.append(f"{rule['label']} => {rule['score']}")

    return "\n".join(lines)


BENEFICIARIES_RUBRIC = _format_numeric_bins(
    "B = Beneficiaries / reach score.",
    "How many unique people directly benefited?",
    BENEFICIARY_BINS,
)

FREQUENCY_RUBRIC = _format_numeric_bins(
    "F = Frequency score.",
    "How many times did the beneficiary experience the intervention?",
    FREQUENCY_BINS,
)

DENSITY_RUBRIC = """
D = Density / depth score.

For this project, D is treated as a constant in the calculator.
The model may still discuss depth qualitatively, but D should not control the final score unless the code is explicitly configured to do so.
Default D = 1.00.
"""

STAGE_RUBRIC = _format_keyword_rules(
    "S = Stage score.",
    "How far along is the implementation?",
    STAGE_KEYWORD_RULES,
)

TIME_RUBRIC = _format_numeric_bins(
    "T = Time score.",
    "How quickly did the initiative reach the current stage? Values are based on months.",
    TIME_MONTH_BINS,
)

EVIDENCE_RUBRIC = _format_keyword_rules(
    "E = Evidence score.",
    "How strong is the proof?",
    EVIDENCE_KEYWORD_RULES,
)

ATTRIBUTION_RUBRIC = _format_numeric_bins(
    "A = Attribution score.",
    "How much of the impact is attributable to Wisdom Council?",
    ATTRIBUTION_PERCENT_BINS,
)

PROBABILITY_RUBRIC = _format_numeric_bins(
    "P = Probability of future success.",
    "If the interviewee gives a 1-10 confidence score, map it using these bins.",
    PROBABILITY_10_POINT_BINS,
)

INTERVIEW_GUIDE = """
Wisdom for Humanity
Wisdom Council IOI Impact Interview Guide

1. ANCHOR CLAIM
"Looking back since the Wisdom Council, what is the most significant project, tool, or initiative you have brought to life?"

2. BENEFICIARIES
"Roughly how many people have directly experienced or benefited from this initiative?"

3. DEPTH OF IMPACT
"When someone experiences your project, how deeply does it affect their life? Are we talking about a brief moment of inspiration, or a profound, long-lasting transformation in their day-to-day reality?"

4. FREQUENCY OF ENGAGEMENT
"How often do people interact with your project? For example, is it a daily habit, a weekly touchpoint, or a one-time event?"

5. STAGE OF DEVELOPMENT
"If you had to pinpoint where this project is right now, are you still in the design phase, testing an early prototype, or have you fully deployed and started to scale it?"

6. TIME TO LAUNCH
"How quickly did you move from the initial idea at the retreat to getting a tangible version up and running?"

7. EVIDENCE OF IMPACT
"What kind of tangible feedback or tracking data are you collecting to demonstrate this impact?"

8. ATTRIBUTION TO THE COUNCIL
"Out of 100 percent, how much credit would you give the Wisdom Council for making this project a reality?"

9. PROBABILITY OF FUTURE SUCCESS
"On a scale from 1 to 10, how confident are you that this initiative will continue to scale and succeed over the next couple of years?"

10. ALIGNMENT WITH LIFE MISSION
"At the Wisdom Council, you shared your core life mission with the group. How does this new initiative serve as a vehicle to bring that specific mission into reality?"
"""

FULL_RUBRIC_TEXT = "\n\n".join(
    [
        BENEFICIARIES_RUBRIC,
        FREQUENCY_RUBRIC,
        DENSITY_RUBRIC,
        STAGE_RUBRIC,
        TIME_RUBRIC,
        EVIDENCE_RUBRIC,
        ATTRIBUTION_RUBRIC,
        PROBABILITY_RUBRIC,
        INTERVIEW_GUIDE,
    ]
)