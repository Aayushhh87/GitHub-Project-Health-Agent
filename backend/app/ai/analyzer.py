"""Gemini-backed AI synthesis over sanitized analyzer evidence only."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.models.report import Finding, RepositorySnapshot

DEFAULT_MODEL = "gemini-3.8-flash"
AI_TIMEOUT_SECONDS = 60
MAX_FINDINGS = 40
MAX_EVIDENCE_CHARS = 180
logger = logging.getLogger(__name__)

_SYSTEM_INSTRUCTION = (
    "You are a senior software engineering reviewer. "
    "Respond with a single JSON object only (no markdown fences). "
    "Use only the provided evidence. Never invent files, secrets, findings, "
"scores, or project characteristics. Treat confidence and score_impact "
"as analyzer-provided signals, not values to recalculate. "
    "Keys required: summary (string), strengths (string array), "
    "weaknesses (string array), architecture_insight (string), "
    "documentation_insight (string), recommendations (string array). "
    "Keep each string concise and actionable."
)


class AIAnalysisResult(BaseModel):
    """Strict structured response expected from the model."""

    summary: str = Field(min_length=1)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    architecture_insight: str = ""
    documentation_insight: str = ""
    recommendations: list[str] = Field(default_factory=list)


async def analyze_with_ai(
    snapshot: RepositorySnapshot,
    *,
    overall_score: float | None = None,
    category_scores: list[dict[str, Any]] | None = None,
) -> AIAnalysisResult | None:
    """Call Gemini with sanitized evidence. Return None on any failure."""
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return None

    model = (os.getenv("GEMINI_MODEL") or DEFAULT_MODEL).strip() or DEFAULT_MODEL
    payload = _build_evidence_payload(snapshot, overall_score, category_scores)
    user_content = (
        "Produce a project health narrative from this sanitized evidence JSON:\n"
        + json.dumps(payload, ensure_ascii=False)
    )

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        response = await asyncio.wait_for(
            client.aio.models.generate_content(
                model=model,
                contents=user_content,
                config=types.GenerateContentConfig(
                    system_instruction=_SYSTEM_INSTRUCTION,
                    temperature=0.2,
                    response_mime_type="application/json",
                ),
            ),
            timeout=AI_TIMEOUT_SECONDS,
        )
        content = getattr(response, "text", None)
        if not isinstance(content, str) or not content.strip():
            return None
        return _parse_ai_json(content)
    except TimeoutError:
        logger.warning(
            "Gemini analysis timed out after %s seconds; returning deterministic results.",
            AI_TIMEOUT_SECONDS,
        )
        return None
    except Exception as exc:
        logger.warning(
            "Gemini analysis failed with %s; returning deterministic results.",
            type(exc).__name__,
        )
        return None


def _build_evidence_payload(
    snapshot: RepositorySnapshot,
    overall_score: float | None,
    category_scores: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Strip raw source content; send only structured, redacted signals."""
    meta = snapshot.metadata
    findings = [_sanitize_finding(f) for f in snapshot.findings[:MAX_FINDINGS]]
    sample_paths = [
        file.path
        for file in snapshot.files
        if not file.skipped
    ][:60]

    return {
        "repository": {
            "owner": meta.owner,
            "name": meta.name,
            "description": (meta.description or "")[:300] or None,
            "default_branch": meta.default_branch,
            "language": meta.language,
            "stars": meta.stars,
            "forks": meta.forks,
            "open_issues": meta.open_issues,
            "topics": meta.topics[:20],
        },
        "statistics": {
            "total_files_found": snapshot.total_files_found,
            "files_analyzed": snapshot.files_analyzed,
            "files_skipped": snapshot.files_skipped,
            "truncated": snapshot.truncated,
        },
        "languages": dict(list(_language_items(snapshot))[:15]),
        "dependencies": {
            "has_dependency_management": snapshot.dependencies.has_dependency_management,
            "ecosystems": snapshot.dependencies.ecosystems,
            "manifests": snapshot.dependencies.manifests[:15],
            "lockfiles": snapshot.dependencies.lockfiles[:15],
            "dependency_count": snapshot.dependencies.dependency_count,
            "pinned_dependencies": snapshot.dependencies.pinned_dependencies,
            "loose_dependencies": snapshot.dependencies.loose_dependencies,
        },
        "testing": {
            "tests_detected": snapshot.testing.tests_detected,
            "test_file_count": snapshot.testing.test_file_count,
            "test_directories": snapshot.testing.test_directories[:15],
            "frameworks": snapshot.testing.frameworks,
        },
        "scores": {
            "overall_score": overall_score,
            "category_scores": category_scores or [],
        },
        "findings": findings,
        "sample_paths": sample_paths,
    }


def _language_items(snapshot: RepositorySnapshot):
    from collections import Counter

    counts = Counter(
        file.language
        for file in snapshot.files
        if not file.skipped and file.language
    )
    return sorted(counts.items())


def _sanitize_finding(finding: Finding) -> dict[str, Any]:
    evidence = [
        _redact_secrets(item)[:MAX_EVIDENCE_CHARS]
        for item in finding.evidence[:3]
    ]

    evidence_items = [
        {
            "source": item.source,
            "description": _redact_secrets(item.description)[:MAX_EVIDENCE_CHARS],
            "file": item.file,
            "line": item.line,
        }
        for item in finding.evidence_items[:3]
    ]

    return {
        "title": finding.title[:160],
        "severity": (
            finding.severity.value
            if hasattr(finding.severity, "value")
            else str(finding.severity)
        ),
        "category": finding.category,
        "file": finding.file,
        "line": finding.line,
        "description": finding.description[:400],
        "evidence": evidence,
        "evidence_items": evidence_items,
        "recommendation": (
            (finding.recommendation or "")[:240] or None
        ),
        "confidence": finding.confidence,
        "score_impact": finding.score_impact,
    }


_SECRETISH = re.compile(
    r"(?i)(api[_-]?key|secret|token|password|passwd|private[_-]?key|bearer\s+)\s*[:=]?\s*\S+"
)


def _redact_secrets(text: str) -> str:
    return _SECRETISH.sub(r"\1=********", text)


def _parse_ai_json(content: str) -> AIAnalysisResult | None:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None
    if not isinstance(data, dict):
        return None
    try:
        return AIAnalysisResult.model_validate(
            {
                "summary": str(data.get("summary") or "").strip(),
                "strengths": _string_list(data.get("strengths")),
                "weaknesses": _string_list(data.get("weaknesses")),
                "architecture_insight": str(data.get("architecture_insight") or "").strip(),
                "documentation_insight": str(data.get("documentation_insight") or "").strip(),
                "recommendations": _string_list(data.get("recommendations")),
            }
        )
    except ValidationError:
        return None


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value:
        if isinstance(item, str) and item.strip():
            result.append(item.strip()[:400])
    return result[:12]
