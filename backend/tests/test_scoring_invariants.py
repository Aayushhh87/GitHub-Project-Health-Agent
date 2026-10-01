"""Invariant tests for deterministic scoring behavior."""

from __future__ import annotations

import inspect

from app.models.report import (
    Finding,
    RepositoryFile,
    RepositoryInfo,
    RepositorySnapshot,
    Severity,
)
from app.scoring.engine import calculate_scores


def _snapshot(findings: list[Finding]) -> RepositorySnapshot:
    return RepositorySnapshot(
        metadata=RepositoryInfo(
            url="https://github.com/owner/repo",
            owner="owner",
            name="repo",
            description=None,
            default_branch="main",
            stars=0,
            forks=0,
            open_issues=0,
            language=None,
            size_kb=0,
            topics=[],
        ),
        files=[
            RepositoryFile(
                path="src/main.py",
                content="print('hello')\n",
            )
        ],
        findings=findings,
    )


def _finding(
    severity: Severity,
    category: str = "Code Quality",
    title: str = "Finding",
) -> Finding:
    return Finding(
        title=title,
        severity=severity,
        category=category,
        description="Test finding",
    )


def _scores(snapshot: RepositorySnapshot) -> dict[str, float | None]:
    categories, overall = calculate_scores(snapshot)
    return {
        **{category.category: category.score for category in categories},
        "overall": overall,
    }


def test_scores_are_always_within_bounds() -> None:
    scores = _scores(
        _snapshot(
            [
                _finding(Severity.CRITICAL),
                _finding(Severity.HIGH, category="Security"),
                _finding(Severity.MEDIUM, category="Testing"),
            ]
        )
    )

    assert all(0 <= score <= 100 for score in scores.values() if score is not None)


def test_same_snapshot_is_deterministic() -> None:
    snapshot = _snapshot(
        [
            _finding(Severity.HIGH),
            _finding(Severity.LOW, category="Security"),
        ]
    )

    assert _scores(snapshot) == _scores(snapshot)


def test_finding_order_does_not_change_scores() -> None:
    findings = [
        _finding(Severity.HIGH),
        _finding(Severity.LOW, category="Security"),
        _finding(Severity.MEDIUM, category="Testing"),
    ]
    snapshot = _snapshot(findings)
    shuffled = _snapshot(list(reversed(findings)))

    assert _scores(snapshot) == _scores(shuffled)


def test_adding_a_finding_never_increases_a_category_score() -> None:
    before = _scores(_snapshot([]))
    after = _scores(_snapshot([_finding(Severity.LOW)]))

    assert after["Code Quality"] <= before["Code Quality"]
    assert after["overall"] <= before["overall"]


def test_info_findings_do_not_change_scores() -> None:
    clean = _scores(_snapshot([]))
    informational = _scores(_snapshot([_finding(Severity.INFO)]))

    assert informational == clean


def test_ai_fields_are_not_inputs_to_scoring() -> None:
    parameters = inspect.signature(calculate_scores).parameters

    assert list(parameters) == ["snapshot"]
    assert "ai_enabled" not in parameters
    assert "summary" not in parameters
