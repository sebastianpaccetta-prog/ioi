"""
postprocess.py

Runs deterministic cleanup after the model extracts text.

The model reads the transcript.
Then rubric_engine.py recalculates the official variable scores from the extracted text.
"""

from backend.models import ExtractionResult
from backend.rubric_engine import apply_rubric_engine


def postprocess_extraction(extraction: ExtractionResult) -> ExtractionResult:
    """
    Apply deterministic rubric scoring to the model extraction.
    """

    return apply_rubric_engine(extraction)