"""
rubric_state.py

Mutable runtime state for the rubric bands.

The values in `rubric_config.py` are the *defaults*. The frontend can edit
the bands at runtime via the /rubric endpoint; those edits are stored here
(and persisted to data/rubric_overrides.json) and consumed by rubric_engine.

This lets the user reshape, split, or rescore the bands of every IOI
variable without touching the source code.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from threading import Lock
from typing import Any

from backend.rubric_config import (
    ATTRIBUTION_PERCENT_BINS,
    BENEFICIARY_BINS,
    EVIDENCE_KEYWORD_RULES,
    FREQUENCY_BINS,
    PROBABILITY_10_POINT_BINS,
    STAGE_KEYWORD_RULES,
    TIME_MONTH_BINS,
)


_OVERRIDES_PATH = Path(__file__).resolve().parent.parent / "data" / "rubric_overrides.json"

_NUMERIC_KEYS = ("B", "F", "T", "A", "P")
_KEYWORD_KEYS = ("S", "E")

_NUMERIC_DEFAULTS: dict[str, list[dict[str, Any]]] = {
    "B": BENEFICIARY_BINS,
    "F": FREQUENCY_BINS,
    "T": TIME_MONTH_BINS,
    "A": ATTRIBUTION_PERCENT_BINS,
    "P": PROBABILITY_10_POINT_BINS,
}

_KEYWORD_DEFAULTS: dict[str, list[dict[str, Any]]] = {
    "S": STAGE_KEYWORD_RULES,
    "E": EVIDENCE_KEYWORD_RULES,
}

_lock = Lock()
_state: dict[str, dict[str, list[dict[str, Any]]]] = {
    "numeric": {k: copy.deepcopy(v) for k, v in _NUMERIC_DEFAULTS.items()},
    "keyword": {k: copy.deepcopy(v) for k, v in _KEYWORD_DEFAULTS.items()},
}


def _coerce_numeric_bin(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("each bin must be an object")
    label = str(raw.get("label", "")).strip()
    if not label:
        raise ValueError("bin missing 'label'")

    def _opt_num(key: str) -> float | None:
        v = raw.get(key)
        if v is None or v == "":
            return None
        try:
            return float(v)
        except (TypeError, ValueError) as e:
            raise ValueError(f"bin '{label}' has non-numeric '{key}'") from e

    min_v = _opt_num("min")
    max_v = _opt_num("max")
    score = raw.get("score")
    try:
        score_v = float(score)
    except (TypeError, ValueError) as e:
        raise ValueError(f"bin '{label}' has non-numeric 'score'") from e

    return {
        "label": label,
        "min": min_v,
        "max": max_v,
        "min_inclusive": bool(raw.get("min_inclusive", True)),
        "max_inclusive": bool(raw.get("max_inclusive", True)),
        "score": score_v,
    }


def _coerce_keyword_rule(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("each rule must be an object")
    label = str(raw.get("label", "")).strip()
    if not label:
        raise ValueError("rule missing 'label'")
    score = raw.get("score")
    try:
        score_v = float(score)
    except (TypeError, ValueError) as e:
        raise ValueError(f"rule '{label}' has non-numeric 'score'") from e

    keywords_raw = raw.get("keywords", [])
    if isinstance(keywords_raw, str):
        keywords = [k.strip() for k in keywords_raw.split(",") if k.strip()]
    elif isinstance(keywords_raw, list):
        keywords = [str(k).strip() for k in keywords_raw if str(k).strip()]
    else:
        raise ValueError(f"rule '{label}' has invalid 'keywords'")

    return {"label": label, "score": score_v, "keywords": keywords}


def _validate_payload(payload: Any) -> dict[str, dict[str, list[dict[str, Any]]]]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    numeric_in = payload.get("numeric", {})
    keyword_in = payload.get("keyword", {})
    if not isinstance(numeric_in, dict) or not isinstance(keyword_in, dict):
        raise ValueError("'numeric' and 'keyword' must be objects")

    out: dict[str, dict[str, list[dict[str, Any]]]] = {"numeric": {}, "keyword": {}}

    for var in _NUMERIC_KEYS:
        bins_raw = numeric_in.get(var)
        if bins_raw is None:
            out["numeric"][var] = copy.deepcopy(_state["numeric"][var])
            continue
        if not isinstance(bins_raw, list) or not bins_raw:
            raise ValueError(f"numeric '{var}' must be a non-empty list")
        out["numeric"][var] = [_coerce_numeric_bin(b) for b in bins_raw]

    for var in _KEYWORD_KEYS:
        rules_raw = keyword_in.get(var)
        if rules_raw is None:
            out["keyword"][var] = copy.deepcopy(_state["keyword"][var])
            continue
        if not isinstance(rules_raw, list) or not rules_raw:
            raise ValueError(f"keyword '{var}' must be a non-empty list")
        out["keyword"][var] = [_coerce_keyword_rule(r) for r in rules_raw]

    return out


def _persist_locked() -> None:
    try:
        _OVERRIDES_PATH.parent.mkdir(parents=True, exist_ok=True)
        _OVERRIDES_PATH.write_text(json.dumps(_state, indent=2))
    except OSError:
        pass


def _load_persisted() -> None:
    if not _OVERRIDES_PATH.exists():
        return
    try:
        raw = json.loads(_OVERRIDES_PATH.read_text())
    except (OSError, json.JSONDecodeError):
        return
    try:
        validated = _validate_payload(raw)
    except ValueError:
        return
    _state["numeric"] = validated["numeric"]
    _state["keyword"] = validated["keyword"]


_load_persisted()


def get_state() -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Return a deep copy of the current rubric state."""
    with _lock:
        return copy.deepcopy(_state)


def set_state(payload: Any) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Replace rubric state with the validated payload, persist, and return it."""
    validated = _validate_payload(payload)
    with _lock:
        _state["numeric"] = validated["numeric"]
        _state["keyword"] = validated["keyword"]
        _persist_locked()
        return copy.deepcopy(_state)


def reset_state() -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Reset to compile-time defaults and persist."""
    with _lock:
        _state["numeric"] = {k: copy.deepcopy(v) for k, v in _NUMERIC_DEFAULTS.items()}
        _state["keyword"] = {k: copy.deepcopy(v) for k, v in _KEYWORD_DEFAULTS.items()}
        _persist_locked()
        return copy.deepcopy(_state)


def get_numeric_bins(var: str) -> list[dict[str, Any]]:
    with _lock:
        return copy.deepcopy(_state["numeric"][var])


def get_keyword_rules(var: str) -> list[dict[str, Any]]:
    with _lock:
        return copy.deepcopy(_state["keyword"][var])
