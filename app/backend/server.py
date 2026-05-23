"""
server.py — HTTP wrapper around the IOI pipeline.

Exposes:
    GET  /health
    POST /analyze      multipart with one or more files (.pdf/.docx/.txt)
    POST /recompute    JSON: { analysis_id, claim_overrides: { claim_id: {B,F,D,S,T,E,A,P} } }

Lives next to the `backend/` package so it can do `from backend.pipeline import ...`.
Run from this directory:
    uvicorn server:app --reload --port 8000
"""

from __future__ import annotations

import io
import json
import uuid
from pathlib import Path
from typing import Dict, List

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.models import (
    ExtractedClaim,
    NoClaimsExplanation,
    PipelineResult,
    ScoringControls,
)
from backend.pipeline import run_pipeline
from backend.scoring import score_claims, summarize_scores
from backend import rubric_state
import backend.extractor as _extractor


# ── LLM JSON sanitizer ────────────────────────────────────────────────────────
#
# Smaller local models (e.g. llama3.2:3b) sometimes return JSON that almost-but-
# not-quite matches the strict pydantic schema. The most common mistakes:
#   • metric_evidence / metric_reasoning values are numbers instead of strings
#   • time_score_T comes back as raw months (e.g. 12) instead of the 0..1.2 score
#   • other 0..1 scores overflow because the model echoes raw counts/percentages
#
# We monkey-patch the extractor's JSON parser to coerce these before validation.
# The downstream `apply_rubric_engine` postprocessor recomputes the official
# scores from the `raw_*` text fields anyway — these placeholder numerics just
# need to satisfy the type constraints.

_FLOAT_SCORE_FIELDS_0_1 = (
    "beneficiaries_score_B",
    "frequency_score_F",
    "density_score_D",
    "stage_score_S",
    "evidence_score_E",
    "attribution_score_A",
    "probability_score_P",
)


def _sanitize_extraction_payload(raw: dict) -> dict:
    """Coerce common LLM output mistakes into the strict schema."""
    if not isinstance(raw, dict):
        return raw

    # Top-level no_claims_reason: must be a string. Some LLMs return null,
    # a list, or omit it entirely.
    ncr = raw.get("no_claims_reason")
    if ncr is None:
        raw["no_claims_reason"] = ""
    elif not isinstance(ncr, str):
        raw["no_claims_reason"] = str(ncr)

    # Tiny LLMs (e.g. llama3.2:3b) sometimes return a single claim under "claim"
    # or top-level fields instead of inside a "claims" array. Recover the shape.
    if not isinstance(raw.get("claims"), list):
        single = raw.get("claim")
        if isinstance(single, dict):
            raw["claims"] = [single]
        elif "claim_id" in raw or "claim_summary" in raw:
            raw["claims"] = [dict(raw)]
        else:
            raw["claims"] = []

    claims = raw["claims"]
    if not isinstance(claims, list):
        return raw

    # Fill missing required score fields with neutral placeholders. The
    # downstream rubric_engine recomputes the official scores from raw_* text
    # fields, so these placeholders only need to satisfy Pydantic.
    _REQUIRED_SCORES = {
        "beneficiaries_score_B": 0.5,
        "frequency_score_F": 0.5,
        "density_score_D": 0.5,
        "stage_score_S": 0.5,
        "time_score_T": 1.0,
        "evidence_score_E": 0.5,
        "attribution_score_A": 0.5,
        "probability_score_P": 0.5,
    }
    for idx, claim in enumerate(claims):
        if not isinstance(claim, dict):
            continue
        for fld, default in _REQUIRED_SCORES.items():
            if fld not in claim or claim[fld] is None:
                claim[fld] = default
        if not str(claim.get("claim_id", "")).strip():
            claim["claim_id"] = f"claim_{idx + 1}"
        if not str(claim.get("claim_summary", "")).strip():
            claim["claim_summary"] = "(model did not provide a summary)"

    for claim in claims:
        if not isinstance(claim, dict):
            continue

        # 1. metric_evidence / metric_reasoning must be {str: str}
        for dict_field in ("metric_evidence", "metric_reasoning"):
            obj = claim.get(dict_field)
            if isinstance(obj, dict):
                claim[dict_field] = {
                    str(k): ("" if v is None else str(v)) for k, v in obj.items()
                }
            elif obj is None:
                claim[dict_field] = {}
            else:
                claim[dict_field] = {}

        # 2. raw_* fields must be strings
        for k in list(claim.keys()):
            if k.startswith("raw_") and not isinstance(claim[k], str):
                claim[k] = "" if claim[k] is None else str(claim[k])

        # 3. supporting_quotes / missing_information must be lists of strings
        for list_field in ("supporting_quotes", "missing_information"):
            val = claim.get(list_field)
            if isinstance(val, list):
                claim[list_field] = [
                    str(x) for x in val if x is not None
                ]
            elif val is None:
                claim[list_field] = []
            else:
                claim[list_field] = [str(val)]

        # 4. clamp 0..1 numeric scores
        for f in _FLOAT_SCORE_FIELDS_0_1:
            if f in claim:
                try:
                    v = float(claim[f])
                except (TypeError, ValueError):
                    v = 0.5
                claim[f] = max(0.0, min(1.0, v))

        # 5. time_score_T: max 1.2; if model returned raw months, neutralize.
        if "time_score_T" in claim:
            try:
                v = float(claim["time_score_T"])
            except (TypeError, ValueError):
                v = 1.0
            if v < 0:
                v = 0.0
            elif v > 1.2:
                # Likely "12 months" or similar raw value — let rubric_engine
                # recompute from raw_time_to_launch. Set neutral 1.0 placeholder.
                v = 1.0
            claim["time_score_T"] = v

        # 6. confidence must be in [0, 1]
        if "confidence" in claim:
            try:
                c = float(claim["confidence"])
            except (TypeError, ValueError):
                c = 0.7
            claim["confidence"] = max(0.0, min(1.0, c))

        # 7. extraction_notes must be string
        if "extraction_notes" in claim and not isinstance(
            claim["extraction_notes"], str
        ):
            claim["extraction_notes"] = (
                "" if claim["extraction_notes"] is None else str(claim["extraction_notes"])
            )

        # 8. claim_id / claim_summary must be strings
        for sf in ("claim_id", "claim_summary"):
            if sf in claim and not isinstance(claim[sf], str):
                claim[sf] = "" if claim[sf] is None else str(claim[sf])

    return raw


_original_extract_json = _extractor._extract_json_object

# Captures the AI's original metric_reasoning per (claim_id, variable) before
# the deterministic rubric_engine overwrites it. Module-global is fine for the
# single-user local prototype.
_last_ai_reasoning: Dict[str, Dict[str, str]] = {}
_last_ai_extraction_notes: Dict[str, str] = {}


def _patched_extract_json(text: str) -> dict:
    raw = _sanitize_extraction_payload(_original_extract_json(text))

    _last_ai_reasoning.clear()
    _last_ai_extraction_notes.clear()
    for claim in raw.get("claims", []):
        cid = str(claim.get("claim_id", "")).strip().replace(" ", "_").lower()
        if not cid:
            continue
        reasoning = claim.get("metric_reasoning", {})
        if isinstance(reasoning, dict):
            _last_ai_reasoning[cid] = {
                str(k): str(v) for k, v in reasoning.items() if v is not None
            }
        notes = claim.get("extraction_notes", "")
        if isinstance(notes, str) and notes.strip():
            _last_ai_extraction_notes[cid] = notes.strip()

    return raw


_extractor._extract_json_object = _patched_extract_json


app = FastAPI(title="IOI Analyzer API", version="0.2.0")

import os as _os
_raw_origins = _os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")
_allowed_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Frontend-friendly response models ─────────────────────────────────────────


class ParameterView(BaseModel):
    key: str          # "B", "F", "D", "S", "T", "E", "A", "P"
    name: str         # human label
    value: float
    min: float
    max: float
    raw: str          # raw human-readable extracted answer (e.g. "70 students")
    evidence: str     # transcript text used (from metric_evidence)
    reasoning: str    # plain-English reason (from metric_reasoning, may be rubric-derived)
    ai_reasoning: str # the AI's original explanation of how raw → value
    rubric_applied: bool  # true if the deterministic rubric_engine produced reasoning


class ClaimView(BaseModel):
    claim_id: str
    summary: str
    confidence: float
    needs_manual_review: bool
    ioi_score: float
    mass: float
    velocity: float
    causal_credibility: float
    probability: float
    formula: str
    parameters: List[ParameterView]
    supporting_quotes: List[str]
    missing_information: List[str]
    ai_extraction_notes: str


class AnalysisResponse(BaseModel):
    analysis_id: str
    transcripts: List[str]
    interviewee_name: str
    total_ioi_score: float
    average_ioi_score: float
    average_extraction_confidence: float
    formula: str
    provider: str
    claims: List[ClaimView]
    no_claims_reason: str = ""
    no_claims_explanation: NoClaimsExplanation | None = None


class RecomputeRequest(BaseModel):
    analysis_id: str
    claim_overrides: Dict[str, Dict[str, float]]


# ── Persistent transcript counter ─────────────────────────────────────────────

_COUNTER_FILE = Path("data/transcript_count.json")
_COUNTER_FILE.parent.mkdir(parents=True, exist_ok=True)
_INITIAL_COUNT = 24


def _read_count() -> int:
    try:
        return int(json.loads(_COUNTER_FILE.read_text())["count"])
    except Exception:
        return _INITIAL_COUNT


def _increment_count() -> int:
    count = _read_count() + 1
    _COUNTER_FILE.write_text(json.dumps({"count": count}))
    return count


# ── In-memory store ───────────────────────────────────────────────────────────

_store: Dict[str, "AnalysisCache"] = {}


class AnalysisCache(BaseModel):
    """Everything we need to recompute without re-running extraction."""
    transcripts: List[str]
    interviewee_name: str
    controls: ScoringControls
    claims: List[ExtractedClaim]
    provider: str
    no_claims_reason: str = ""
    no_claims_explanation: NoClaimsExplanation | None = None



# ── Variable metadata (the 8 IOI knobs) ───────────────────────────────────────

VAR_LABELS = {
    "B": ("Beneficiaries", 0.0, 1.0),
    "F": ("Frequency", 0.0, 1.0),
    "D": ("Density / Depth", 0.0, 1.0),
    "S": ("Stage", 0.0, 1.0),
    "T": ("Time score", 0.0, 1.20),
    "E": ("Evidence", 0.0, 1.0),
    "A": ("Attribution", 0.0, 1.0),
    "P": ("Probability of Sustaining", 0.0, 1.0),
}

VAR_TO_FIELD = {
    "B": ("beneficiaries_score_B", "raw_beneficiaries"),
    "F": ("frequency_score_F", "raw_frequency"),
    "D": ("density_score_D", "raw_depth"),
    "S": ("stage_score_S", "raw_stage"),
    "T": ("time_score_T", "raw_time_to_launch"),
    "E": ("evidence_score_E", "raw_evidence"),
    "A": ("attribution_score_A", "raw_attribution"),
    "P": ("probability_score_P", "raw_probability"),
}


# ── Helpers ───────────────────────────────────────────────────────────────────


def _read_upload(filename: str, content: bytes) -> str:
    """Convert an uploaded file to plain text."""
    name = (filename or "").lower()

    if name.endswith(".txt"):
        return content.decode("utf-8", errors="replace")

    if name.endswith(".docx"):
        # Reuse the backend's reader by writing to a tmp path? Simpler: use python-docx directly.
        from docx import Document
        doc = Document(io.BytesIO(content))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts).strip()

    if name.endswith(".pdf"):
        from pypdf import PdfReader
        try:
            reader = PdfReader(io.BytesIO(content), strict=False)
        except Exception as e:
            raise HTTPException(
                status_code=422,
                detail=f"Could not parse PDF {filename}: {e}. Try re-saving or exporting the PDF.",
            )
        parts: List[str] = []
        for page in reader.pages:
            try:
                parts.append(page.extract_text() or "")
            except Exception:
                continue
        return "\n".join(parts).strip()

    raise HTTPException(status_code=400, detail=f"Unsupported file type: {filename}")


def _claim_to_view(scored, controls: ScoringControls) -> ClaimView:
    claim = scored.extracted
    ai_per_var = _last_ai_reasoning.get(claim.claim_id, {})
    ai_notes = _last_ai_extraction_notes.get(claim.claim_id, claim.extraction_notes or "")

    params: List[ParameterView] = []
    for var_key, (label, vmin, vmax) in VAR_LABELS.items():
        score_field, raw_field = VAR_TO_FIELD[var_key]
        current_reasoning = str(claim.metric_reasoning.get(var_key, "") or "")
        ai_reasoning_for_var = str(ai_per_var.get(var_key, "") or "")
        # Heuristic: rubric_engine's text always starts with one of these phrases.
        rubric_applied = current_reasoning.startswith(
            ("Detected", "Matched", "No ", "Mapped", "Approximated")
        )
        # If rubric did NOT run and AI reasoning was the same as current, dedupe.
        if not ai_reasoning_for_var:
            ai_reasoning_for_var = current_reasoning if not rubric_applied else ""

        params.append(
            ParameterView(
                key=var_key,
                name=label,
                value=float(getattr(claim, score_field)),
                min=vmin,
                max=vmax,
                raw=str(getattr(claim, raw_field, "") or ""),
                evidence=str(claim.metric_evidence.get(var_key, "") or ""),
                reasoning=current_reasoning,
                ai_reasoning=ai_reasoning_for_var,
                rubric_applied=rubric_applied,
            )
        )

    return ClaimView(
        claim_id=claim.claim_id,
        summary=claim.claim_summary,
        confidence=claim.confidence,
        needs_manual_review=scored.needs_manual_review,
        ioi_score=scored.ioi_score,
        mass=scored.mass,
        velocity=scored.velocity,
        causal_credibility=scored.causal_credibility,
        probability=scored.probability,
        formula=scored.formula_used,
        parameters=params,
        supporting_quotes=list(claim.supporting_quotes),
        missing_information=list(claim.missing_information),
        ai_extraction_notes=ai_notes,
    )


def _to_response(
    analysis_id: str,
    cache: AnalysisCache,
    result: PipelineResult,
) -> AnalysisResponse:
    return AnalysisResponse(
        analysis_id=analysis_id,
        transcripts=cache.transcripts,
        interviewee_name=result.interviewee_name,
        total_ioi_score=result.total_ioi_score,
        average_ioi_score=result.average_ioi_score,
        average_extraction_confidence=result.average_extraction_confidence,
        formula=(
            result.scored_claims[0].formula_used
            if result.scored_claims
            else "IOI = (B*F*D)^mass_weight * velocity^velocity_weight * sqrt(E*A)^credibility_weight * P^probability_weight * alignment_multiplier"
        ),
        provider=cache.provider,
        claims=[_claim_to_view(sc, cache.controls) for sc in result.scored_claims],
        no_claims_reason=(
            cache.no_claims_reason if not result.scored_claims else ""
        ),
        no_claims_explanation=(
            cache.no_claims_explanation if not result.scored_claims else None
        ),
    )


# ── Routes ────────────────────────────────────────────────────────────────────


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/stats")
def stats() -> Dict[str, int]:
    return {"transcript_count": _read_count()}


@app.get("/rubric")
def get_rubric() -> dict:
    """Return current rubric bands (numeric bins + keyword rules)."""
    return rubric_state.get_state()


class RubricUpdate(BaseModel):
    numeric: Dict[str, List[Dict[str, object]]] | None = None
    keyword: Dict[str, List[Dict[str, object]]] | None = None


@app.put("/rubric")
def put_rubric(update: RubricUpdate) -> dict:
    """Replace the rubric bands. Persists to data/rubric_overrides.json."""
    try:
        return rubric_state.set_state(update.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/rubric/reset")
def reset_rubric() -> dict:
    """Restore the rubric bands to compile-time defaults."""
    return rubric_state.reset_state()


@app.post("/analyze", response_model=AnalysisResponse)
async def analyze(files: List[UploadFile] = File(...)) -> AnalysisResponse:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    texts: List[str] = []
    names: List[str] = []
    for upload in files:
        raw = await upload.read()
        try:
            text = _read_upload(upload.filename or "file", raw)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=422,
                detail=f"Could not read {upload.filename}: {e}",
            )
        if not text.strip():
            raise HTTPException(
                status_code=422,
                detail=f"{upload.filename} produced no readable text",
            )
        texts.append(text)
        names.append(upload.filename or "file")

    combined = "\n\n--- NEXT TRANSCRIPT ---\n\n".join(texts)
    controls = ScoringControls()

    # Provider selection:
    #   "auto"   → Claude if a valid sk-ant- key is in .env, else Ollama
    #   "ollama" → force local Ollama (must be running on localhost:11434)
    #   "claude" → force Anthropic API
    # The pipeline will raise if the chosen provider is unavailable; we surface
    # a friendly 502 in that case.
    try:
        result = run_pipeline(
            transcript=combined,
            source_name=", ".join(names),
            controls=controls,
            export_excel=False,
            use_mock_extractor=False,
            llm_provider="auto",
        )
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=(
                f"Extraction failed: {e}. "
                "Check that a valid ANTHROPIC_API_KEY is set in backend/.env."
            ),
        )

    # Determine provider that was actually used (mirrors pipeline.choose_llm_provider).
    from backend.config import get_settings, looks_like_valid_anthropic_key
    provider_used = "claude" if looks_like_valid_anthropic_key(get_settings().anthropic_api_key) else "ollama"

    analysis_id = str(uuid.uuid4())
    cache = AnalysisCache(
        transcripts=names,
        interviewee_name=result.interviewee_name,
        controls=controls,
        claims=[sc.extracted for sc in result.scored_claims],
        provider=provider_used,
        no_claims_reason=result.no_claims_reason or "",
        no_claims_explanation=result.no_claims_explanation,
    )
    _store[analysis_id] = cache

    if not result.scored_claims:
        print(
            f"[analyze] No claims detected for {names}. "
            f"Reason: {cache.no_claims_reason or '(no reason provided)'}"
        )

    _increment_count()
    return _to_response(analysis_id, cache, result)


@app.post("/recompute", response_model=AnalysisResponse)
def recompute(req: RecomputeRequest) -> AnalysisResponse:
    cache = _store.get(req.analysis_id)
    if cache is None:
        raise HTTPException(status_code=404, detail="Analysis not found")

    # Apply overrides to the cached extracted claims.
    updated_claims: List[ExtractedClaim] = []
    for claim in cache.claims:
        overrides = req.claim_overrides.get(claim.claim_id, {})
        if not overrides:
            updated_claims.append(claim)
            continue

        patch: Dict[str, float] = {}
        for var_key, new_val in overrides.items():
            if var_key not in VAR_TO_FIELD:
                continue
            field_name, _ = VAR_TO_FIELD[var_key]
            _, vmin, vmax = VAR_LABELS[var_key]
            clamped = max(vmin, min(vmax, float(new_val)))
            patch[field_name] = clamped

        updated_claims.append(claim.model_copy(update=patch))

    # Recompute scores with the same controls.
    scored = score_claims(updated_claims, cache.controls)
    total, avg, avg_conf = summarize_scores(scored)

    # Persist updated state for future recomputes.
    cache.claims = updated_claims
    _store[req.analysis_id] = cache

    pseudo_result = PipelineResult(
        interviewee_name=cache.interviewee_name,
        source_name=", ".join(cache.transcripts),
        created_at=__import__("datetime").datetime.now(),
        controls=cache.controls,
        scored_claims=scored,
        total_ioi_score=total,
        average_ioi_score=avg,
        average_extraction_confidence=avg_conf,
        no_claims_reason=cache.no_claims_reason,
        no_claims_explanation=cache.no_claims_explanation,
    )

    return _to_response(req.analysis_id, cache, pseudo_result)
