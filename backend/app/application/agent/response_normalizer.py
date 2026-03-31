from __future__ import annotations

from app.domain.models.session import AnalysisResult


def normalize_analysis_payload(raw_payload: dict) -> AnalysisResult:
    return AnalysisResult.model_validate(raw_payload)
