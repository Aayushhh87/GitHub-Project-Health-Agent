"""Regression tests for scoring version 2."""

from __future__ import annotations

from app.models.report import (
    DependencyReport,
    Finding,
    RepositoryFile,
    RepositoryInfo,
    RepositorySnapshot,
    Severity,
    TestingReport,
)
from app.scoring.engine import calculate_score_breakdown


def _snapshot(
    *,
    loc: int = 500,
    findings: list[Finding] | None = None,
    analyzed: int = 1,
    skipped: int = 0,
    truncated: bool = False,
    tests: bool = True,
    docs: bool = True,
) -> RepositorySnapshot:
    files = [
        RepositoryFile(
            path="src/main.py",
            content="line\n" * loc,
        )
    ]
    if docs:
        files.append(RepositoryFile(path="README.md", content="# README\n"))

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
        files=files,
        findings=findings or [],
        files_analyzed=analyzed,
        files_skipped=skipped,
        truncated=truncated,
        testing=TestingReport(
            tests_detected=tests,
            test_file_count=1 if tests else 0,
            frameworks=["pytest"] if tests else [],
        ),
        dependencies=DependencyReport(),
    )


def _finding(
    severity: Severity,
    *,
    title: str = "Repeated issue",
    category: str = "Code Quality",
) -> Finding:
    return Finding(
        title=title,
        severity=severity,
        category=category,
        description="Test finding",
    )


def _category(result, category: str) -> float:
    return next(
        score.score
        for score in result.category_scores
        if score.category == category
    )


def test_per_rule_diminishing_returns_cap_noisy_rule() -> None:
    one = calculate_score_breakdown(
        _snapshot(findings=[_finding(Severity.LOW)])
    )
    many = calculate_score_breakdown(
        _snapshot(findings=[_finding(Severity.LOW) for _ in range(100)])
    )

    one_deduction = 100 - _category(one, "Code Quality")
    many_deduction = 100 - _category(many, "Code Quality")
    assert many_deduction <= one_deduction * 2


def test_size_fairness_for_same_repeated_rule_mix() -> None:
    small = calculate_score_breakdown(
        _snapshot(
            loc=500,
            findings=[_finding(Severity.HIGH) for _ in range(5)],
        )
    )
    large = calculate_score_breakdown(
        _snapshot(
            loc=5_000,
            findings=[_finding(Severity.HIGH) for _ in range(50)],
        )
    )

    assert abs(_category(small, "Code Quality") - _category(large, "Code Quality")) <= 10


def test_critical_deduction_is_not_scaled_down_for_large_repositories() -> None:
    small = calculate_score_breakdown(
        _snapshot(loc=500, findings=[_finding(Severity.CRITICAL)])
    )
    large = calculate_score_breakdown(
        _snapshot(loc=50_000, findings=[_finding(Severity.CRITICAL)])
    )

    assert _category(small, "Code Quality") == _category(large, "Code Quality")


def test_coverage_changes_band_but_not_headline_score() -> None:
    full = calculate_score_breakdown(
        _snapshot(analyzed=10, skipped=0)
    )
    partial = calculate_score_breakdown(
        _snapshot(analyzed=6, skipped=4)
    )

    assert full.overall_score == partial.overall_score
    assert partial.score_high - partial.score_low > full.score_high - full.score_low


def test_truncation_widens_band() -> None:
    complete = calculate_score_breakdown(_snapshot(analyzed=10))
    truncated = calculate_score_breakdown(
        _snapshot(analyzed=10, truncated=True)
    )

    assert truncated.score_high - truncated.score_low > complete.score_high - complete.score_low


def test_score_band_stays_within_bounds() -> None:
    result = calculate_score_breakdown(
        _snapshot(
            findings=[
                _finding(Severity.CRITICAL),
                _finding(Severity.HIGH, category="Security"),
            ],
            analyzed=1,
            skipped=100,
            truncated=True,
        )
    )

    assert 0 <= result.score_low <= result.overall_score <= result.score_high <= 100


def test_v2_breakdown_is_deterministic_and_order_invariant() -> None:
    findings = [
        _finding(Severity.LOW, title="A"),
        _finding(Severity.HIGH, title="B"),
        _finding(Severity.LOW, title="A"),
    ]
    first = calculate_score_breakdown(_snapshot(findings=findings))
    second = calculate_score_breakdown(_snapshot(findings=list(reversed(findings))))

    assert first == second


def test_golden_score_bands() -> None:
    cases = [
        (
            "clean small",
            _snapshot(loc=500),
            (95, 100),
        ),
        (
            "noisy small",
            _snapshot(
                loc=500,
                findings=[
                    _finding(Severity.HIGH, title=f"High {index}")
                    for index in range(10)
                ],
            ),
            (65, 100),
        ),
        (
            "clean large",
            _snapshot(loc=50_000),
            (95, 100),
        ),
        (
            "noisy large",
            _snapshot(
                loc=50_000,
                findings=[
                    _finding(Severity.HIGH, title=f"High {index}")
                    for index in range(10)
                ],
            ),
            (75, 100),
        ),
        (
            "no tests",
            _snapshot(tests=False),
            (80, 95),
        ),
        (
            "no docs baseline",
            _snapshot(docs=False),
            (90, 100),
        ),
    ]

    for name, snapshot, (low, high) in cases:
        result = calculate_score_breakdown(snapshot)
        assert low <= result.overall_score <= high, name
