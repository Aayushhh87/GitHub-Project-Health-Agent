from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Severity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CategoryStatus(str, Enum):
    NOT_STARTED = "not_started"
    PENDING = "pending"
    COMPLETE = "complete"


class EvidenceItem(BaseModel):
    """Structured evidence supporting a finding."""

    source: str
    description: str
    file: str | None = None
    line: int | None = Field(default=None, ge=1)


class AnalysisRequest(BaseModel):
    repository_url: str = Field(min_length=1)


class RepositoryInfo(BaseModel):
    url: str
    owner: str
    name: str
    description: str | None = None
    default_branch: str
    stars: int = Field(ge=0)
    forks: int = Field(ge=0)
    open_issues: int = Field(ge=0)
    language: str | None = None
    size_kb: int = Field(default=0, ge=0)
    topics: list[str] = Field(default_factory=list)


class RepositoryFile(BaseModel):
    path: str
    size: int = Field(default=0, ge=0)
    type: Literal["file"] = "file"
    language: str | None = None
    content: str | None = None
    skipped: bool = False
    skip_reason: str | None = None


class RepositoryFileSummary(BaseModel):
    path: str
    size: int = Field(default=0, ge=0)
    type: Literal["file"] = "file"
    language: str | None = None
    skipped: bool = False
    skip_reason: str | None = None


class Finding(BaseModel):
    title: str
    severity: Severity

    description: str

    category: str = "General"

    # Backward-compatible human-readable evidence.
    evidence: list[str] = Field(default_factory=list)

    # New structured evidence.
    evidence_items: list[EvidenceItem] = Field(
        default_factory=list
    )

    file: str | None = None

    line: int | None = Field(
        default=None,
        ge=1,
    )

    recommendation: str | None = None

    # Confidence in the analyzer's finding.
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
    )

    # Explicit scoring impact.
    # 0 means the finding does not affect the score.
    score_impact: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
    )


class DependencyReport(BaseModel):
    has_dependency_management: bool = False
    ecosystems: list[str] = Field(default_factory=list)
    manifests: list[str] = Field(default_factory=list)
    lockfiles: list[str] = Field(default_factory=list)
    dependency_count: int | None = None
    production_dependencies: int | None = None
    development_dependencies: int | None = None
    pinned_dependencies: int | None = None
    loose_dependencies: int | None = None


class TestingReport(BaseModel):
    tests_detected: bool = False
    test_file_count: int = 0
    test_directories: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    evidence_files: list[str] = Field(default_factory=list)


class RepositorySnapshot(BaseModel):
    metadata: RepositoryInfo

    files: list[RepositoryFile] = Field(
        default_factory=list
    )

    directories: list[str] = Field(
        default_factory=list
    )

    total_files_found: int = Field(
        default=0,
        ge=0,
    )

    files_analyzed: int = Field(
        default=0,
        ge=0,
    )

    files_skipped: int = Field(
        default=0,
        ge=0,
    )

    total_source_size: int = Field(
        default=0,
        ge=0,
    )

    truncated: bool = False

    truncation_reason: str | None = None

    findings: list[Finding] = Field(
        default_factory=list
    )

    dependencies: DependencyReport = Field(
        default_factory=DependencyReport
    )

    testing: TestingReport = Field(
        default_factory=TestingReport
    )


class RepositoryStatistics(BaseModel):
    total_files_found: int = Field(
        default=0,
        ge=0,
    )

    files_analyzed: int = Field(
        default=0,
        ge=0,
    )

    files_skipped: int = Field(
        default=0,
        ge=0,
    )

    total_source_size: int = Field(
        default=0,
        ge=0,
    )

    truncated: bool = False

    truncation_reason: str | None = None


class CategoryScore(BaseModel):
    category: str

    score: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    status: CategoryStatus


class ScoreBreakdownItem(BaseModel):
    rule_key: str
    severity: Severity
    occurrence_count: int = Field(ge=0)
    raw_deduction: float = Field(ge=0)
    applied_deduction: float = Field(ge=0)


class HealthReport(BaseModel):
    repository: RepositoryInfo

    overall_score: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    scoring_version: str | None = None

    score_low: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    score_high: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )

    coverage_ratio: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    size_factor: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    analyzed_loc: int | None = Field(
        default=None,
        ge=0,
    )

    score_breakdown: dict[str, list[ScoreBreakdownItem]] | None = None

    category_scores: list[CategoryScore] = Field(
        default_factory=list
    )

    summary: str

    findings: list[Finding] = Field(
        default_factory=list
    )

    recommendations: list[str] = Field(
        default_factory=list
    )

    phase: str

    statistics: RepositoryStatistics = Field(
        default_factory=RepositoryStatistics
    )

    stats: RepositoryStatistics = Field(
        default_factory=RepositoryStatistics
    )

    dependencies: DependencyReport = Field(
        default_factory=DependencyReport
    )

    testing: TestingReport = Field(
        default_factory=TestingReport
    )

    languages: dict[str, int] = Field(
        default_factory=dict
    )

    files: list[RepositoryFileSummary] = Field(
        default_factory=list
    )

    strengths: list[str] = Field(
        default_factory=list
    )

    weaknesses: list[str] = Field(
        default_factory=list
    )

    architecture_insight: str | None = None

    documentation_insight: str | None = None

    ai_enabled: bool = False