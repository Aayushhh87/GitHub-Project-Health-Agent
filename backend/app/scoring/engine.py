"""Deterministic, explainable scoring from repository evidence."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import PurePosixPath

from app.models.report import (
    CategoryScore,
    CategoryStatus,
    DependencyReport,
    Finding,
    RepositorySnapshot,
    Severity,
    TestingReport,
)

SEVERITY_DEDUCTIONS: dict[Severity, float] = {
    Severity.CRITICAL: 25.0,
    Severity.HIGH: 15.0,
    Severity.MEDIUM: 8.0,
    Severity.LOW: 3.0,
    Severity.INFO: 0.0,
}

SCORING_VERSION = "2.0"
REFERENCE_LOC = 3_000
MIN_SIZE_FACTOR = 0.15
DIMINISHING_RETURN_RATE = 0.5
MAX_BREAKDOWN_ITEMS = 10

CATEGORY_WEIGHTS: dict[str, float] = {
    "Code Quality": 0.25,
    "Security": 0.30,
    "Testing": 0.20,
    "Dependencies": 0.15,
    "Documentation": 0.10,
}

SCORED_CATEGORIES = tuple(CATEGORY_WEIGHTS.keys())

_CATEGORY_ALIASES: dict[str, str] = {
    "code quality": "Code Quality",
    "quality": "Code Quality",
    "security": "Security",
    "dependencies": "Dependencies",
    "dependency": "Dependencies",
    "testing": "Testing",
    "tests": "Testing",
    "documentation": "Documentation",
    "docs": "Documentation",
}

_SEVERITY_ORDER = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}


@dataclass(frozen=True)
class FindingScoreBreakdown:
    rule_key: str
    severity: Severity
    occurrence_count: int
    raw_deduction: float
    applied_deduction: float


@dataclass(frozen=True)
class ScoreBreakdown:
    category_scores: list[CategoryScore]
    overall_score: float
    score_low: float
    score_high: float
    coverage_ratio: float
    size_factor: float
    analyzed_loc: int
    breakdown: dict[str, list[FindingScoreBreakdown]]


def calculate_scores(
    snapshot: RepositorySnapshot,
) -> tuple[list[CategoryScore], float]:
    """Calculate category scores and the weighted overall score."""

    result = calculate_score_breakdown(snapshot)
    return result.category_scores, result.overall_score


def calculate_score_breakdown(
    snapshot: RepositorySnapshot,
) -> ScoreBreakdown:
    """Calculate scores plus deterministic evidence and deduction details."""

    by_category = _group_findings(snapshot.findings)
    size_factor = _size_factor(snapshot)

    raw_scores = {
        "Code Quality": _score_from_findings(
            by_category["Code Quality"],
            size_factor,
        ),
        "Security": _score_from_findings(
            by_category["Security"],
            size_factor,
        ),
        "Testing": _score_testing(
            by_category["Testing"],
            snapshot.testing,
            size_factor,
        ),
        "Dependencies": _score_dependencies(
            by_category["Dependencies"],
            snapshot.dependencies,
            size_factor,
        ),
        "Documentation": _score_documentation(snapshot),
    }

    category_scores = [
        CategoryScore(
            category=category,
            score=round(raw_scores[category], 1),
            status=CategoryStatus.COMPLETE,
        )
        for category in SCORED_CATEGORIES
    ]

    overall = sum(
        raw_scores[category] * weight
        for category, weight in CATEGORY_WEIGHTS.items()
    )

    overall_score = round(
        max(0.0, min(100.0, overall)),
        1,
    )
    coverage_ratio = _coverage_ratio(snapshot)
    half_width = min(
        25.0,
        max(2.0, 2.0 + 25.0 * (1.0 - coverage_ratio)),
    )
    if snapshot.truncated:
        half_width += 3.0
    half_width = min(25.0, half_width)

    return ScoreBreakdown(
        category_scores=category_scores,
        overall_score=overall_score,
        score_low=round(max(0.0, overall_score - half_width), 1),
        score_high=round(min(100.0, overall_score + half_width), 1),
        coverage_ratio=round(coverage_ratio, 6),
        size_factor=round(size_factor, 6),
        analyzed_loc=_analyzed_loc(snapshot),
        breakdown={
            category: _finding_breakdown(
                by_category[category],
                size_factor,
            )
            for category in SCORED_CATEGORIES
        },
    )


def _normalize_category(category: str) -> str | None:
    return _CATEGORY_ALIASES.get(category.strip().lower())


def _group_findings(
    findings: list[Finding],
) -> dict[str, list[Finding]]:
    grouped = {
        category: []
        for category in SCORED_CATEGORIES
    }

    for finding in findings:
        category = _normalize_category(finding.category)

        if category:
            grouped[category].append(finding)

    return grouped


def _finding_deduction(finding: Finding) -> float:
    """Calculate the score impact of one finding.

    Confidence reduces the impact of uncertain findings.
    score_impact, when provided, overrides the default severity impact.
    """

    if finding.severity == Severity.INFO:
        return 0.0

    base = finding.score_impact
    if base <= 0:
        base = SEVERITY_DEDUCTIONS.get(
            finding.severity,
            0.0,
        )

    return min(
        100.0,
        max(0.0, base * finding.confidence),
    )


def _score_from_findings(
    findings: list[Finding],
    size_factor: float = 1.0,
) -> float:
    """Score a category using evidence-backed findings."""

    total_deduction = _total_finding_deduction(findings, size_factor)

    return max(
        0.0,
        min(100.0, 100.0 - total_deduction),
    )


def _score_testing(
    findings: list[Finding],
    testing: TestingReport,
    size_factor: float = 1.0,
) -> float:
    score = _score_from_findings(findings, size_factor)

    if not testing.tests_detected:
        score = min(score, 40.0)

    elif (
        testing.test_file_count == 0
        and not testing.frameworks
    ):
        score = min(score, 55.0)

    return max(0.0, min(100.0, score))


def _score_dependencies(
    findings: list[Finding],
    dependencies: DependencyReport,
    size_factor: float = 1.0,
) -> float:
    score = _score_from_findings(findings, size_factor)

    if not dependencies.has_dependency_management:
        return score

    loose = dependencies.loose_dependencies or 0
    total = dependencies.dependency_count or 0

    if total > 0:
        loose_ratio = loose / total

        if loose_ratio > 0.5:
            score = max(0.0, score - 5.0)

    return max(0.0, min(100.0, score))


def _finding_sort_key(finding: Finding) -> tuple[object, ...]:
    return (
        _SEVERITY_ORDER.get(finding.severity, len(_SEVERITY_ORDER)),
        _rule_key(finding),
        (finding.file or "").replace("\\", "/").lower(),
        finding.file or "",
        finding.line or 0,
        finding.description,
        tuple(finding.evidence),
    )


def _rule_key(finding: Finding) -> str:
    return re.sub(r"\s+", " ", finding.title.strip().lower())


def _scaled_finding_deduction(
    finding: Finding,
    occurrence: int,
    size_factor: float,
) -> tuple[float, float]:
    base = _finding_deduction(finding)
    raw = base * DIMINISHING_RETURN_RATE ** occurrence
    if finding.severity == Severity.CRITICAL:
        return raw, raw
    return raw, raw * size_factor


def _total_finding_deduction(
    findings: list[Finding],
    size_factor: float,
) -> float:
    grouped: dict[tuple[Severity, str], list[Finding]] = {}
    for finding in sorted(findings, key=_finding_sort_key):
        grouped.setdefault((finding.severity, _rule_key(finding)), []).append(finding)

    total = 0.0
    for group in grouped.values():
        for occurrence, finding in enumerate(group):
            _, applied = _scaled_finding_deduction(
                finding,
                occurrence,
                size_factor,
            )
            total += applied

    return total


def _finding_breakdown(
    findings: list[Finding],
    size_factor: float,
) -> list[FindingScoreBreakdown]:
    grouped: dict[tuple[Severity, str], list[Finding]] = {}
    for finding in sorted(findings, key=_finding_sort_key):
        grouped.setdefault((finding.severity, _rule_key(finding)), []).append(finding)

    items: list[FindingScoreBreakdown] = []
    for (severity, rule_key), group in grouped.items():
        deductions = [
            _scaled_finding_deduction(finding, occurrence, size_factor)
            for occurrence, finding in enumerate(group)
        ]
        items.append(
            FindingScoreBreakdown(
                rule_key=rule_key,
                severity=severity,
                occurrence_count=len(group),
                raw_deduction=round(sum(raw for raw, _ in deductions), 6),
                applied_deduction=round(sum(applied for _, applied in deductions), 6),
            )
        )

    return sorted(
        items,
        key=lambda item: (
            -item.applied_deduction,
            _SEVERITY_ORDER.get(item.severity, len(_SEVERITY_ORDER)),
            item.rule_key,
        ),
    )[:MAX_BREAKDOWN_ITEMS]


def _analyzed_loc(snapshot: RepositorySnapshot) -> int:
    return sum(
        len(file.content.splitlines())
        for file in snapshot.files
        if not file.skipped and file.content is not None
    )


def _size_factor(snapshot: RepositorySnapshot) -> float:
    analyzed_loc = _analyzed_loc(snapshot)
    return min(
        1.0,
        max(
            MIN_SIZE_FACTOR,
            math.sqrt(REFERENCE_LOC / max(analyzed_loc, 1)),
        ),
    )


def _coverage_ratio(snapshot: RepositorySnapshot) -> float:
    return max(
        0.0,
        min(
            1.0,
            snapshot.files_analyzed / max(
                1,
                snapshot.files_analyzed + snapshot.files_skipped,
            ),
        ),
    )


def _score_documentation(
    snapshot: RepositorySnapshot,
) -> float:
    """Calculate documentation score from observable repository evidence."""

    paths = {
        file.path.replace("\\", "/").lower()
        for file in snapshot.files
        if not file.skipped
    }

    directories = {
        directory.replace("\\", "/").lower()
        for directory in snapshot.directories
    }

    score = 35.0

    readme_names = {
        "readme",
        "readme.md",
        "readme.rst",
        "readme.txt",
        "readme.markdown",
    }

    if any(
        PurePosixPath(path).name in readme_names
        for path in paths
    ):
        score += 30.0

    documentation_directories = {
        "docs",
        "doc",
        "documentation",
        "wiki",
    }

    if any(
        part in documentation_directories
        for path in paths | directories
        for part in PurePosixPath(path).parts
    ):
        score += 15.0

    if any(
        PurePosixPath(path).name
        in {
            "contributing.md",
            "contributing.rst",
            "contributing",
        }
        for path in paths
    ):
        score += 8.0

    if any(
        PurePosixPath(path).name
        in {
            "license",
            "license.md",
            "license.txt",
            "copying",
        }
        for path in paths
    ):
        score += 7.0

    if any(
        PurePosixPath(path).name
        in {
            "changelog.md",
            "changelog",
            "history.md",
            "changes.md",
        }
        for path in paths
    ):
        score += 5.0

    description = snapshot.metadata.description

    if description and len(description.strip()) > 20:
        score += 5.0

    return max(0.0, min(100.0, score))