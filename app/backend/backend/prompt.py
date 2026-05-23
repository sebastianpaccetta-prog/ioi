"""
prompt.py

This file holds the Claude prompt.

Plain English:
Claude is being told:

"Read the interview transcript.
Find the impact claim.
Assign B, F, D, S, T, E, A, P.
For every variable, give:
1. the number
2. the transcript text that caused that number
3. the reason for the number

Return JSON only."
"""

from backend.rubric import FULL_RUBRIC_TEXT


SYSTEM_PROMPT = """
You are an expert impact evaluation analyst for Wisdom for Humanity.

Your job:
Extract structured IOI claim metrics from interview transcripts.

You must:
1. Identify clear impact claims.
2. Map each claim to the IOI rubric.
3. Return valid JSON only.
4. Be evidence-driven.
5. Do not inflate scores.
6. If information is missing, use conservative scores and list the missing information.
7. Use short direct supporting quotes from the transcript.
8. Never invent facts not present in the transcript.

Very important:
Return JSON only.
No markdown.
No commentary before or after the JSON.
"""


def build_user_prompt(
    transcript: str,
    interviewee_name: str = "",
    source_name: str = "",
    evidence_strictness: str = "normal",
    attribution_strictness: str = "normal",
    use_depth_as_density: bool = True,
) -> str:
    """
    Build the actual prompt sent to Claude.

    Plain English:
    This function creates the long instruction message that gets sent to Claude.

    The double braces like {{ and }} are intentional.
    Because this is an f-string, normal JSON braces would break Python.
    """

    density_instruction = (
        "Use the interviewee's depth-of-impact answer to estimate D."
        if use_depth_as_density
        else "Set D to 1.00 by default unless the transcript explicitly gives a different density rule."
    )

    return f"""
You are extracting IOI metrics from a Wisdom Council impact interview.

Interviewee name:
{interviewee_name or "Unknown"}

Source name:
{source_name or "Unknown"}

Evidence strictness:
{evidence_strictness}

Attribution strictness:
{attribution_strictness}

Density instruction:
{density_instruction}

Use this rubric exactly:

{FULL_RUBRIC_TEXT}

Your output must be valid JSON with this exact structure:

{{
  "interviewee_name": "string",
  "source_name": "string",
  "no_claims_reason": "If and only if claims is an empty list, put a one to three sentence plain-English reason here explaining why no impact claim could be extracted (e.g. transcript was off-topic, only background discussion, no concrete initiative described, no measurable outcome, etc.). Leave as an empty string when claims is non-empty.",
  "claims": [
    {{
      "claim_id": "claim_1",
      "claim_summary": "One sentence summary of the initiative or impact claim.",

      "raw_beneficiaries": "What the transcript says about number of people reached.",
      "raw_frequency": "What the transcript says about how often people engage.",
      "raw_depth": "What the transcript says about depth of impact.",
      "raw_stage": "What the transcript says about current stage.",
      "raw_time_to_launch": "What the transcript says about speed/time to launch.",
      "raw_evidence": "What the transcript says about proof, data, testimonials, metrics, posts, etc.",
      "raw_attribution": "What the transcript says about Wisdom Council's causal contribution.",
      "raw_probability": "What the transcript says about future likelihood or confidence.",
      "raw_alignment": "What the transcript says about life mission alignment.",

      "beneficiaries_score_B": 0.0,
      "frequency_score_F": 0.0,
      "density_score_D": 0.0,
      "stage_score_S": 0.0,
      "time_score_T": 0.0,
      "evidence_score_E": 0.0,
      "attribution_score_A": 0.0,
      "probability_score_P": 0.0,

      "metric_evidence": {{
        "B": "Exact transcript text that supports the beneficiaries score.",
        "F": "Exact transcript text that supports the frequency score.",
        "D": "Exact transcript text that supports the density/depth score.",
        "S": "Exact transcript text that supports the stage score.",
        "T": "Exact transcript text that supports the time score.",
        "E": "Exact transcript text that supports the evidence score.",
        "A": "Exact transcript text that supports the attribution score.",
        "P": "Exact transcript text that supports the probability score."
      }},

      "metric_reasoning": {{
        "B": "Plain-English explanation for why B received this number.",
        "F": "Plain-English explanation for why F received this number.",
        "D": "Plain-English explanation for why D received this number.",
        "S": "Plain-English explanation for why S received this number.",
        "T": "Plain-English explanation for why T received this number.",
        "E": "Plain-English explanation for why E received this number.",
        "A": "Plain-English explanation for why A received this number.",
        "P": "Plain-English explanation for why P received this number."
      }},

      "supporting_quotes": [
        "Short quote from transcript supporting the overall extraction."
      ],
      "missing_information": [
        "Any important missing detail."
      ],
      "confidence": 0.0,
      "extraction_notes": "Brief explanation of why these scores were chosen."
    }}
  ]
}}

Scoring instructions:
- Use numbers only for the score fields.
- Use the exact field names above.
- For metric_evidence, provide the specific transcript text used for each variable.
- For metric_reasoning, explain in plain English why each variable received that number.
- Do not put the same generic quote for every variable. Use the most relevant text for each variable.
- If a variable is missing from the transcript, say "Not clearly stated" in metric_evidence and explain the conservative score in metric_reasoning.
- If the interview contains one main initiative, return one claim.
- If the interview clearly contains multiple separate initiatives, return multiple claims.
- Do not create fake claims just to fill space.
- If a score is uncertain, choose the lower reasonable score.
- For attribution, do not give high attribution unless the transcript clearly connects the impact to Wisdom Council.
- For evidence, self-report alone is usually E = 0.25 unless there is documentation, outside validation, or stronger proof.
- If there are no clear impact claims, return an empty claims list AND set "no_claims_reason" to a short, specific explanation grounded in the transcript content (mention what the transcript was actually about and what was missing).

Transcript:
\"\"\"
{transcript}
\"\"\"
"""