"""
excel_export.py

This exports the IOI result into a simple evaluator-friendly Excel file.

Main goal:
For every claim, show one row for each variable:

B, F, D, S, T, E, A, P

Each row shows:
- variable
- assigned score
- what the variable means
- raw extracted answer
- transcript evidence used by the model
- model justification
- final IOI score for the claim

This file is intentionally not fancy.
It is made for a human reviewer to quickly inspect:
"Why did the model assign this number?"
"""

from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from backend.models import PipelineResult


HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True)
BOLD_FONT = Font(bold=True)


VARIABLE_INFO = {
    "B": {
        "name": "Beneficiaries",
        "meaning": "How many people directly experienced or benefited from the initiative.",
        "score_attr": "beneficiaries_score_B",
        "raw_attr": "raw_beneficiaries",
    },
    "F": {
        "name": "Frequency",
        "meaning": "How often beneficiaries interacted with the initiative.",
        "score_attr": "frequency_score_F",
        "raw_attr": "raw_frequency",
    },
    "D": {
        "name": "Density / Depth",
        "meaning": "How deep or transformative the impact was for each beneficiary.",
        "score_attr": "density_score_D",
        "raw_attr": "raw_depth",
    },
    "S": {
        "name": "Stage",
        "meaning": "How far along the initiative is: idea, design, prototype, deployed, or scaling.",
        "score_attr": "stage_score_S",
        "raw_attr": "raw_stage",
    },
    "T": {
        "name": "Time",
        "meaning": "How quickly the initiative moved from idea to current stage / launch.",
        "score_attr": "time_score_T",
        "raw_attr": "raw_time_to_launch",
    },
    "E": {
        "name": "Evidence",
        "meaning": "How strong the proof is: anecdotal, documented, third-party, audited, etc.",
        "score_attr": "evidence_score_E",
        "raw_attr": "raw_evidence",
    },
    "A": {
        "name": "Attribution",
        "meaning": "How much of the impact can reasonably be credited to Wisdom Council.",
        "score_attr": "attribution_score_A",
        "raw_attr": "raw_attribution",
    },
    "P": {
        "name": "Probability",
        "meaning": "How likely the initiative is to continue, scale, or succeed in the future.",
        "score_attr": "probability_score_P",
        "raw_attr": "raw_probability",
    },
}


def _style_header_row(ws, row_number: int = 1) -> None:
    """
    Make the header row readable.
    """

    for cell in ws[row_number]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )


def _autosize_columns(ws) -> None:
    """
    Resize columns and wrap long text.
    """

    for column_cells in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column_cells[0].column)

        for cell in column_cells:
            value = cell.value

            if value is None:
                continue

            max_length = max(max_length, len(str(value)))

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

        ws.column_dimensions[column_letter].width = min(max_length + 2, 75)


def _write_key_value_rows(ws, rows: list[tuple[str, Any]]) -> None:
    """
    Write key-value rows into a sheet.
    """

    for row_index, (key, value) in enumerate(rows, start=1):
        ws.cell(row=row_index, column=1, value=key)
        ws.cell(row=row_index, column=2, value=value)
        ws.cell(row=row_index, column=1).font = BOLD_FONT


def _safe_dict_get(dictionary: dict[str, str] | None, key: str) -> str:
    """
    Safely get a value from a dictionary.

    Models sometimes omit metric_evidence or metric_reasoning.
    This prevents Excel export from breaking.
    """

    if not dictionary:
        return ""

    value = dictionary.get(key, "")

    if value is None:
        return ""

    return str(value)


def _get_raw_answer(claim, raw_attr: str) -> str:
    """
    Get the raw extracted answer for a variable.
    """

    value = getattr(claim, raw_attr, "")

    if value is None:
        return ""

    return str(value)


def _get_metric_evidence(claim, variable: str, raw_attr: str) -> str:
    """
    Get evidence text for a variable.

    Priority:
    1. metric_evidence["B"], etc.
    2. raw_beneficiaries/raw_frequency/etc.
    3. fallback message
    """

    evidence = _safe_dict_get(claim.metric_evidence, variable)

    if evidence:
        return evidence

    raw_answer = _get_raw_answer(claim, raw_attr)

    if raw_answer:
        return raw_answer

    return "No specific evidence text returned by the model for this variable."


def _get_metric_reasoning(claim, variable: str) -> str:
    """
    Get reasoning for a variable.

    Priority:
    1. metric_reasoning["B"], etc.
    2. extraction_notes
    3. fallback message
    """

    reasoning = _safe_dict_get(claim.metric_reasoning, variable)

    if reasoning:
        return reasoning

    if claim.extraction_notes:
        return (
            "No variable-specific reasoning returned. "
            f"General extraction notes: {claim.extraction_notes}"
        )

    return "No reasoning returned by the model for this variable."


def export_pipeline_result_to_excel(
    result: PipelineResult,
    output_path: Path,
) -> Path:
    """
    Export the full pipeline result to Excel.

    Output sheets:
    1. Summary
    2. Metric Review
    3. Formula Output
    4. Controls
    5. Raw Claim Data
    """

    output_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()

    # ------------------------------------------------------------------
    # Sheet 1: Summary
    # ------------------------------------------------------------------
    ws_summary = wb.active
    ws_summary.title = "Summary"

    summary_rows = [
        ("Interviewee", result.interviewee_name),
        ("Source", result.source_name),
        ("Created At", result.created_at.isoformat()),
        ("Number of Claims", len(result.scored_claims)),
        ("Total IOI Score", result.total_ioi_score),
        ("Average IOI Score", result.average_ioi_score),
        ("Average Extraction Confidence", result.average_extraction_confidence),
        ("Excel Path", str(output_path)),
    ]

    _write_key_value_rows(ws_summary, summary_rows)
    _autosize_columns(ws_summary)

    # ------------------------------------------------------------------
    # Sheet 2: Metric Review
    # This is the important one.
    # ------------------------------------------------------------------
    ws_metrics = wb.create_sheet("Metric Review")

    ws_metrics.append(
        [
            "claim_id",
            "claim_summary",
            "variable",
            "variable_name",
            "score_assigned",
            "what_this_variable_means",
            "raw_answer_extracted",
            "text_used_for_score",
            "why_this_score_was_assigned",
            "claim_ioi_score",
            "claim_confidence",
            "needs_manual_review",
        ]
    )

    _style_header_row(ws_metrics, 1)

    for scored in result.scored_claims:
        claim = scored.extracted

        for variable, info in VARIABLE_INFO.items():
            score = getattr(claim, info["score_attr"])
            raw_answer = _get_raw_answer(claim, info["raw_attr"])
            evidence_text = _get_metric_evidence(claim, variable, info["raw_attr"])
            reasoning = _get_metric_reasoning(claim, variable)

            ws_metrics.append(
                [
                    claim.claim_id,
                    claim.claim_summary,
                    variable,
                    info["name"],
                    score,
                    info["meaning"],
                    raw_answer,
                    evidence_text,
                    reasoning,
                    scored.ioi_score,
                    claim.confidence,
                    scored.needs_manual_review,
                ]
            )

    ws_metrics.freeze_panes = "A2"
    _autosize_columns(ws_metrics)

    # ------------------------------------------------------------------
    # Sheet 3: Formula Output
    # ------------------------------------------------------------------
    ws_formula = wb.create_sheet("Formula Output")

    ws_formula.append(
        [
            "claim_id",
            "claim_summary",
            "mass_B_times_F_times_D",
            "velocity",
            "causal_credibility_sqrt_E_times_A",
            "probability_P",
            "final_ioi_score",
            "formula_used",
        ]
    )

    _style_header_row(ws_formula, 1)

    for scored in result.scored_claims:
        claim = scored.extracted

        ws_formula.append(
            [
                claim.claim_id,
                claim.claim_summary,
                scored.mass,
                scored.velocity,
                scored.causal_credibility,
                scored.probability,
                scored.ioi_score,
                scored.formula_used,
            ]
        )

    ws_formula.freeze_panes = "A2"
    _autosize_columns(ws_formula)

    # ------------------------------------------------------------------
    # Sheet 4: Controls
    # ------------------------------------------------------------------
    ws_controls = wb.create_sheet("Controls")

    ws_controls.append(["control_name", "control_value"])
    _style_header_row(ws_controls, 1)

    for key, value in result.controls.model_dump().items():
        ws_controls.append([key, value])

    ws_controls.freeze_panes = "A2"
    _autosize_columns(ws_controls)

    # ------------------------------------------------------------------
    # Sheet 5: Raw Claim Data
    # Backup sheet with everything compactly shown.
    # ------------------------------------------------------------------
    ws_raw = wb.create_sheet("Raw Claim Data")

    ws_raw.append(
        [
            "claim_id",
            "claim_summary",
            "B",
            "F",
            "D",
            "S",
            "T",
            "E",
            "A",
            "P",
            "raw_beneficiaries",
            "raw_frequency",
            "raw_depth",
            "raw_stage",
            "raw_time_to_launch",
            "raw_evidence",
            "raw_attribution",
            "raw_probability",
            "raw_alignment",
            "supporting_quotes",
            "missing_information",
            "confidence",
            "extraction_notes",
        ]
    )

    _style_header_row(ws_raw, 1)

    for scored in result.scored_claims:
        claim = scored.extracted

        ws_raw.append(
            [
                claim.claim_id,
                claim.claim_summary,
                claim.beneficiaries_score_B,
                claim.frequency_score_F,
                claim.density_score_D,
                claim.stage_score_S,
                claim.time_score_T,
                claim.evidence_score_E,
                claim.attribution_score_A,
                claim.probability_score_P,
                claim.raw_beneficiaries,
                claim.raw_frequency,
                claim.raw_depth,
                claim.raw_stage,
                claim.raw_time_to_launch,
                claim.raw_evidence,
                claim.raw_attribution,
                claim.raw_probability,
                claim.raw_alignment,
                " | ".join(claim.supporting_quotes),
                " | ".join(claim.missing_information),
                claim.confidence,
                claim.extraction_notes,
            ]
        )

    ws_raw.freeze_panes = "A2"
    _autosize_columns(ws_raw)

    wb.save(output_path)

    return output_path