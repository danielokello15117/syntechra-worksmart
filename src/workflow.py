"""Session-local workflow state: immutable source, isolated revisions and view."""
from __future__ import annotations
from hashlib import sha256
from typing import MutableMapping
import pandas as pd

DERIVED = ("issues", "working", "audit", "excluded", "exclusion_audit", "pdf_bytes", "pdf_signature", "ai_result", "ai_review", "filters", "analysis_signature")

def activate_dataset(state: MutableMapping, frame: pd.DataFrame, *, raw: bytes, name: str, expected_year: int | None = 2026):
    for key in DERIVED:
        state.pop(key, None)
    state["revision"] = int(state.get("revision", 0)) + 1
    state["review_revision"] = 0
    state["df"] = frame.copy(deep=True).reset_index(drop=True)
    state["original_bytes"] = bytes(raw)
    state["original_name"] = name
    state["source_hash"] = sha256(raw).hexdigest()
    state["expected_year"] = expected_year


def invalidate_review(state):
    for key in ("pdf_bytes", "pdf_signature", "ai_result", "ai_review"):
        state.pop(key, None)
    state["review_revision"] = int(state.get("review_revision", 0)) + 1
