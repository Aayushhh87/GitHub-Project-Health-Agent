"""Presentation dashboard for the GitHub Project Health Agent API."""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any

import httpx
import streamlit as st
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / "backend" / ".env")

API_BASE_URL = os.getenv(
    "STREAMLIT_API_BASE_URL", "http://localhost:8000"
).rstrip("/")
REQUEST_TIMEOUT = httpx.Timeout(300.0, connect=10.0)
SEVERITY_ORDER = ("critical", "high", "medium", "low", "info")
PRIORITY_BY_SEVERITY = {
    "critical": "High Priority",
    "high": "High Priority",
    "medium": "Medium Priority",
    "low": "Low Priority",
    "info": "Low Priority",
}

st.set_page_config(
    page_title="GitHub Project Health Agent",
    page_icon="🩺",
    layout="wide",
)


def _request_error(response: httpx.Response) -> str:
    """Extract the backend's safe, user-facing error message."""
    try:
        payload = response.json()
    except ValueError:
        payload = None

    if isinstance(payload, dict):
        message = payload.get("error") or payload.get("detail")
        if isinstance(message, str) and message.strip():
            return message

    return f"The analysis service returned HTTP {response.status_code}."


def _analyze_repository(repository_url: str) -> dict[str, Any]:
    try:
        response = httpx.post(
            f"{API_BASE_URL}/api/analyze",
            json={"repository_url": repository_url.strip()},
            timeout=REQUEST_TIMEOUT,
        )
    except httpx.InvalidURL as exc:
        raise RuntimeError(
            "The configured STREAMLIT_API_BASE_URL is not a valid URL."
        ) from exc
    except httpx.TimeoutException as exc:
        raise RuntimeError(
            "The analysis service took too long to respond. Please try again."
        ) from exc
    except httpx.RequestError as exc:
        raise RuntimeError(
            "Could not connect to the analysis service. Make sure the FastAPI "
            f"backend is running at {API_BASE_URL}."
        ) from exc

    if not response.is_success:
        raise RuntimeError(_request_error(response))

    try:
        report = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "The analysis service returned an invalid response."
        ) from exc

    if not isinstance(report, dict):
        raise RuntimeError("The analysis service returned an invalid response.")
    return report


def _show_backend_status() -> None:
    try:
        response = httpx.get(
            f"{API_BASE_URL}/api/healthz",
            timeout=httpx.Timeout(3.0, connect=2.0),
        )
        response.raise_for_status()
    except (httpx.HTTPError, httpx.InvalidURL):
        st.sidebar.warning("Analysis backend is not reachable.")
        st.sidebar.caption(f"Expected at `{API_BASE_URL}`")
    else:
        st.sidebar.success("Analysis backend is connected.")


def _number(value: Any) -> float | None:
    if isinstance(value, (int, float)) and math.isfinite(value):
        return float(value)
    return None


def _score_verdict(score: float | None) -> tuple[str, str]:
    if score is None:
        return "Not enough data", "gray"
    if score >= 85:
        return "Excellent", "green"
    if score >= 70:
        return "Good", "blue"
    if score >= 50:
        return "Fair", "orange"
    return "Needs work", "red"


def _render_header() -> None:
    st.title("🩺 GitHub Project Health Agent")
    st.markdown(
        "AI-powered repository health monitoring & improvement assistant"
    )


def _render_repository_form() -> None:
    with st.container(border=True):
        st.subheader("Analyze a public GitHub repository")
        with st.form("repository-analysis"):
            input_column, button_column = st.columns(
                [4, 1],
                vertical_alignment="bottom",
            )
            with input_column:
                repository_url = st.text_input(
                    "GitHub repository URL",
                    value="https://github.com/Aayushhh87/GitHub-Project-Health-Agent",
                    placeholder="https://github.com/owner/repository",
                )
            with button_column:
                submitted = st.form_submit_button(
                    "Analyze",
                    type="primary",
                    icon=":material/search:",
                    width="stretch",
                )

        st.caption(
            "Read-only analysis of public GitHub evidence. Repository code is "
            "not cloned or executed."
        )

    if not submitted:
        return

    st.session_state.pop("health_report", None)
    if not repository_url.strip():
        st.session_state["analysis_error"] = "Enter a GitHub repository URL."
        return

    st.session_state.pop("analysis_error", None)
    try:
        with st.status("🔍 Scanning repository...", expanded=True) as status:
            st.write("Collecting public repository metadata and file evidence.")
            st.write(
                "The backend calculates deterministic scores and optionally "
                "requests a Gemini narrative."
            )
            report = _analyze_repository(repository_url)
            st.session_state["health_report"] = report
            status.update(
                label="Repository analysis complete",
                state="complete",
                expanded=False,
            )
    except RuntimeError as exc:
        st.session_state["analysis_error"] = str(exc)


def _render_analysis_error() -> None:
    message = st.session_state.get("analysis_error")
    if not isinstance(message, str) or not message:
        return

    st.error(message)
    if "rate limit" in message.lower():
        st.caption(
            "Set an optional `GITHUB_TOKEN` in `backend/.env` to increase "
            "GitHub API rate limits."
        )


def _render_repository_profile(repository: dict[str, Any]) -> None:
    name = repository.get("name") or "Repository"
    owner = repository.get("owner")
    st.header(f"{owner}/{name}" if owner else name)

    description = repository.get("description")
    if description:
        st.write(description)

    url = repository.get("url")
    if isinstance(url, str) and url:
        st.markdown(f"[View repository on GitHub]({url})")

    profile_metrics = [
        ("Owner", owner),
        ("Stars", repository.get("stars")),
        ("Forks", repository.get("forks")),
        ("Open issues", repository.get("open_issues")),
    ]
    profile_metrics.extend(
        (label, repository[key])
        for key, label in (
            ("contributors", "Contributors"),
            ("last_activity", "Last activity"),
        )
        if repository.get(key) is not None
    )
    available_metrics = [
        (label, value)
        for label, value in profile_metrics
        if value is not None
    ]

    if available_metrics:
        columns = st.columns(min(len(available_metrics), 4))
        for index, (label, value) in enumerate(available_metrics):
            with columns[index % len(columns)].container(border=True):
                st.metric(label, f"{value:,}" if isinstance(value, int) else value)

    language = repository.get("language")
    topics = repository.get("topics") or []
    details = []
    if language:
        details.append(str(language))
    if topics:
        details.append("Topics: " + ", ".join(str(topic) for topic in topics))
    if details:
        st.caption(" · ".join(details))


def _render_health_score(report: dict[str, Any]) -> None:
    score = _number(report.get("overall_score"))
    label, color = _score_verdict(score)

    st.subheader("Project health")
    with st.container(border=True):
        score_column, context_column = st.columns([1, 2])
        with score_column:
            score_display = f"{score:.0f} / 100" if score is not None else "N/A"
            st.metric("PROJECT HEALTH", score_display)
            st.badge(label, color=color)
            if score is not None:
                st.progress(
                    max(0.0, min(1.0, score / 100)),
                    text=f"{score:.0f}% health score",
                )
        with context_column:
            st.markdown("**Evidence-based project assessment**")
            st.write(report.get("summary", "No analysis summary was returned."))
            score_low = _number(report.get("score_low"))
            score_high = _number(report.get("score_high"))
            if score_low is not None and score_high is not None:
                st.caption(
                    f"Confidence range: {score_low:.0f}–{score_high:.0f} · "
                    f"Scoring version {report.get('scoring_version') or 'unknown'}"
                )


def _available_categories(report: dict[str, Any]) -> list[dict[str, Any]]:
    categories = report.get("category_scores")
    if not isinstance(categories, list):
        return []
    return [
        category
        for category in categories
        if isinstance(category, dict)
        and isinstance(category.get("category"), str)
        and _number(category.get("score")) is not None
    ]


def _render_health_breakdown(report: dict[str, Any]) -> None:
    categories = _available_categories(report)
    if not categories:
        return

    st.subheader("Health breakdown", icon=":material/analytics:")
    columns = st.columns(min(len(categories), 3))
    for index, category in enumerate(categories):
        score = _number(category.get("score"))
        if score is None:
            continue
        with columns[index % len(columns)].container(border=True):
            st.metric(category["category"], f"{score:.0f}/100")
            st.progress(max(0.0, min(1.0, score / 100)))
            if category.get("status") != "complete":
                st.caption(
                    f"Status: {str(category.get('status', 'unknown')).replace('_', ' ')}"
                )


def _render_risk_comparison(report: dict[str, Any]) -> None:
    categories = _available_categories(report)
    if not categories:
        return

    chart_data = [
        {"category": category["category"], "score": _number(category["score"])}
        for category in categories
    ]
    st.subheader("Project risk radar", icon=":material/radar:")
    st.caption(
        "Horizontal comparison of the scored health dimensions. Lower scores "
        "identify areas with more room to improve."
    )
    st.bar_chart(
        chart_data,
        x="score",
        y="category",
        horizontal=True,
        sort="-score",
        x_label="Health score (0–100)",
        y_label="",
        alt="Health scores for the categories returned by the analysis API",
    )


def _quick_insights(report: dict[str, Any]) -> list[tuple[str, str]]:
    insights: list[tuple[str, str]] = []
    categories = _available_categories(report)
    if categories:
        weakest = min(categories, key=lambda item: _number(item["score"]) or 0)
        insights.append(
            (
                "Lowest-scoring dimension",
                f"{weakest['category']} scored "
                f"{_number(weakest['score']):.0f}/100.",
            )
        )

    findings = report.get("findings") or []
    severe_count = sum(
        1
        for finding in findings
        if isinstance(finding, dict)
        and finding.get("severity") in {"critical", "high"}
    )
    if severe_count:
        insights.append(
            (
                "High-severity findings",
                f"The analyzer returned {severe_count} critical or high-severity "
                "finding(s).",
            )
        )

    testing = report.get("testing") or {}
    if testing.get("tests_detected") is False:
        insights.append(
            (
                "Testing evidence",
                "No test files were detected in the analyzed repository evidence.",
            )
        )

    dependencies = report.get("dependencies") or {}
    if dependencies.get("has_dependency_management") is False:
        insights.append(
            (
                "Dependency management",
                "No dependency-management manifest was detected.",
            )
        )

    statistics = report.get("statistics") or {}
    if statistics.get("truncated") or statistics.get("files_skipped", 0):
        skipped = statistics.get("files_skipped", 0)
        insights.append(
            (
                "Analysis coverage",
                f"{skipped} file(s) were skipped"
                + (
                    " and analysis was truncated."
                    if statistics.get("truncated")
                    else "; review coverage before drawing conclusions."
                ),
            )
        )

    findings_by_severity = sorted(
        (
            finding
            for finding in findings
            if isinstance(finding, dict)
            and finding.get("severity") in SEVERITY_ORDER
        ),
        key=lambda finding: SEVERITY_ORDER.index(finding["severity"]),
    )
    for finding in findings_by_severity[:2]:
        title = finding.get("title")
        category = finding.get("category")
        if title:
            insights.append(
                (
                    str(category or "Analyzer finding"),
                    str(title),
                )
            )

    return insights


def _render_quick_insights(report: dict[str, Any]) -> None:
    st.subheader("⚡ Quick Insights", icon=":material/bolt:")
    insights = _quick_insights(report)
    if not insights:
        st.caption(
            "No additional insights were available from the returned analysis."
        )
        return

    columns = st.columns(min(len(insights), 3))
    for index, (title, detail) in enumerate(insights):
        with columns[index % len(columns)].container(border=True):
            st.markdown(f"**{title}**")
            st.write(detail)


def _render_ai_doctor(report: dict[str, Any]) -> None:
    st.subheader("🩺 AI Project Doctor")
    with st.container(border=True):
        if report.get("ai_enabled"):
            st.badge("Gemini narrative generated", color="green")
        else:
            st.badge("Deterministic analysis", color="blue")

        st.markdown("**Overall diagnosis**")
        st.write(report.get("summary", "No diagnosis was returned."))

        strengths = report.get("strengths") or []
        weaknesses = report.get("weaknesses") or []
        if strengths or weaknesses:
            strengths_column, weaknesses_column = st.columns(2)
            with strengths_column:
                st.markdown("**Biggest strengths**")
                for strength in strengths:
                    st.markdown(f"- {strength}")
            with weaknesses_column:
                st.markdown("**Biggest weaknesses**")
                for weakness in weaknesses:
                    st.markdown(f"- {weakness}")
        else:
            categories = _available_categories(report)
            if categories:
                highest = sorted(
                    categories,
                    key=lambda item: _number(item["score"]) or 0,
                    reverse=True,
                )[:2]
                lowest = sorted(
                    categories,
                    key=lambda item: _number(item["score"]) or 0,
                )[:2]
                strengths_column, weaknesses_column = st.columns(2)
                with strengths_column:
                    st.markdown("**Highest-scoring dimensions**")
                    for category in highest:
                        st.markdown(
                            f"- {category['category']}: "
                            f"{_number(category['score']):.0f}/100"
                        )
                with weaknesses_column:
                    st.markdown("**Lowest-scoring dimensions**")
                    for category in lowest:
                        st.markdown(
                            f"- {category['category']}: "
                            f"{_number(category['score']):.0f}/100"
                        )
                st.caption(
                    "These are deterministic category comparisons; Gemini did "
                    "not provide a separate narrative for this run."
                )

        recommendations = report.get("recommendations") or []
        st.markdown("**Top recommendations from this analysis**")
        if recommendations:
            for index, recommendation in enumerate(recommendations[:3], start=1):
                st.markdown(f"{index}. {recommendation}")
        else:
            st.caption("No recommendations were returned.")

        if report.get("ai_enabled"):
            st.caption("Narrative and recommendations include Gemini analysis.")
        elif os.getenv("GEMINI_API_KEY", "").strip():
            st.info(
                "Gemini did not return a usable narrative for this run. "
                "Deterministic analysis is still complete; check the key, model "
                "setting, or provider connectivity."
            )
        else:
            st.info(
                "Gemini is optional. Set `GEMINI_API_KEY` in `backend/.env` "
                "to enable AI-generated strengths, weaknesses, and narrative."
            )

    extra_insights = [
        ("Architecture insight", report.get("architecture_insight")),
        ("Documentation insight", report.get("documentation_insight")),
    ]
    available_insights = [
        (title, text)
        for title, text in extra_insights
        if isinstance(text, str) and text.strip()
    ]
    if available_insights:
        with st.expander("Additional AI insights"):
            for title, text in available_insights:
                st.markdown(f"**{title}**")
                st.write(text)


def _prioritized_recommendations(
    report: dict[str, Any],
) -> dict[str, list[tuple[str, str]]]:
    priorities = {
        "High Priority": [],
        "Medium Priority": [],
        "Low Priority": [],
    }
    findings = report.get("findings") or []
    ordered_findings = sorted(
        (
            finding
            for finding in findings
            if isinstance(finding, dict)
            and finding.get("severity") in PRIORITY_BY_SEVERITY
        ),
        key=lambda finding: SEVERITY_ORDER.index(finding["severity"]),
    )
    seen: set[str] = set()
    for finding in ordered_findings:
        recommendation = finding.get("recommendation")
        if not isinstance(recommendation, str) or not recommendation.strip():
            continue
        if recommendation in seen:
            continue
        seen.add(recommendation)
        priority = PRIORITY_BY_SEVERITY[finding["severity"]]
        title = str(finding.get("title") or "Finding")
        priorities[priority].append((title, recommendation))
    return priorities


def _render_roadmap(report: dict[str, Any]) -> None:
    st.subheader("🎯 Recommended Roadmap")
    st.caption(
        "Finding-linked actions are ordered using the severity assigned by the "
        "analyzer. General recommendations remain unranked."
    )
    priorities = _prioritized_recommendations(report)
    priority_colors = {
        "High Priority": "red",
        "Medium Priority": "orange",
        "Low Priority": "green",
    }
    rendered = 0
    for priority, actions in priorities.items():
        if not actions:
            continue
        rendered += len(actions)
        with st.container(border=True):
            st.badge(priority, color=priority_colors[priority])
            for title, recommendation in actions:
                st.markdown(f"**{title}**")
                st.write(recommendation)

    finding_recommendations = {
        recommendation
        for actions in priorities.values()
        for _, recommendation in actions
    }
    general = [
        recommendation
        for recommendation in (report.get("recommendations") or [])
        if isinstance(recommendation, str)
        and recommendation not in finding_recommendations
    ]
    if general:
        with st.container(border=True):
            st.markdown("**Additional recommendations**")
            st.caption("The analyzer did not assign severity to these items.")
            for recommendation in general:
                st.markdown(f"- {recommendation}")
    elif not rendered:
        st.caption("No finding-linked recommendations were returned.")

    st.caption(
        "No score simulator is shown: the scoring engine does not define "
        "evidence-based score projections for hypothetical actions."
    )


def _executive_summary(report: dict[str, Any]) -> list[tuple[str, str]]:
    score = _number(report.get("overall_score"))
    verdict, _ = _score_verdict(score)
    summary = [
        (
            "Overall health",
            f"{score:.0f}/100 · {verdict}" if score is not None else verdict,
        )
    ]

    categories = _available_categories(report)
    if categories:
        weakest = min(categories, key=lambda item: _number(item["score"]) or 0)
        strongest = max(categories, key=lambda item: _number(item["score"]) or 0)
        summary.extend(
            [
                (
                    "Main area to improve",
                    f"{weakest['category']} ({_number(weakest['score']):.0f}/100)",
                ),
                (
                    "Strongest area",
                    f"{strongest['category']} ({_number(strongest['score']):.0f}/100)",
                ),
            ]
        )

    priorities = _prioritized_recommendations(report)
    top_actions = (
        priorities["High Priority"]
        or priorities["Medium Priority"]
        or priorities["Low Priority"]
    )
    recommendation = (
        top_actions[0][1]
        if top_actions
        else next(iter(report.get("recommendations") or []), None)
    )
    if recommendation:
        summary.append(("Top reported recommendation", str(recommendation)))
    return summary


def _render_executive_summary(report: dict[str, Any]) -> None:
    with st.expander("🎓 Executive Summary"):
        for label, detail in _executive_summary(report):
            st.markdown(f"**{label}**")
            st.write(detail)
        st.caption(
            "A concise summary based only on the returned scores, findings, "
            "and recommendations."
        )


def _render_analysis_coverage(report: dict[str, Any]) -> None:
    with st.expander("Repository evidence and analysis coverage"):
        statistics = report.get("statistics") or {}
        columns = st.columns(3)
        for column, label, key in zip(
            columns,
            ("Files analyzed", "Files skipped", "Files discovered"),
            ("files_analyzed", "files_skipped", "total_files_found"),
        ):
            with column:
                st.metric(label, statistics.get(key, 0))
        if statistics.get("truncated"):
            st.warning(
                statistics.get("truncation_reason")
                or "Analysis was truncated by repository safety limits."
            )

        languages = report.get("languages") or {}
        if languages:
            st.markdown("**Languages detected**")
            st.write(
                ", ".join(
                    f"{name}: {count}" for name, count in languages.items()
                )
            )

        dependencies = report.get("dependencies") or {}
        st.markdown("**Dependencies**")
        st.write(
            "Managed: "
            + ("yes" if dependencies.get("has_dependency_management") else "no")
        )
        if dependencies.get("ecosystems"):
            st.write("Ecosystems: " + ", ".join(dependencies["ecosystems"]))
        if dependencies.get("manifests"):
            st.write("Manifests: " + ", ".join(dependencies["manifests"]))

        testing = report.get("testing") or {}
        st.markdown("**Testing**")
        st.write(
            f"Detected: {'yes' if testing.get('tests_detected') else 'no'}"
            f" · Test files: {testing.get('test_file_count', 0)}"
        )
        if testing.get("frameworks"):
            st.write("Frameworks: " + ", ".join(testing["frameworks"]))


def _render_findings(findings: list[dict[str, Any]]) -> None:
    st.subheader(f"Detailed findings ({len(findings)})")
    if not findings:
        st.success("No findings were detected by the analyzers.")
        return

    present_severities = [
        severity
        for severity in SEVERITY_ORDER
        if any(item.get("severity") == severity for item in findings)
    ]
    selected_severities = st.multiselect(
        "Filter findings by severity",
        options=present_severities,
        default=present_severities,
    )
    visible_findings = [
        item for item in findings if item.get("severity") in selected_severities
    ]
    if not visible_findings:
        st.info("No findings match the selected severity filters.")
        return

    for finding in visible_findings:
        severity = str(finding.get("severity", "info")).upper()
        title = finding.get("title", "Finding")
        location = finding.get("file") or "Repository"
        if finding.get("line"):
            location += f":{finding['line']}"
        with st.expander(f"[{severity}] {title} — {location}"):
            st.caption(finding.get("category", "General"))
            st.write(finding.get("description", ""))
            for evidence in finding.get("evidence", []):
                st.code(evidence, language=None)
            for evidence in finding.get("evidence_items", []):
                if isinstance(evidence, dict) and evidence.get("description"):
                    st.write(evidence["description"])
            recommendation = finding.get("recommendation")
            if recommendation:
                st.markdown(f"**Recommendation:** {recommendation}")


def _render_report(report: dict[str, Any]) -> None:
    repository = report.get("repository")
    if not isinstance(repository, dict):
        st.error("The analysis service returned no repository metadata.")
        return

    _render_repository_profile(repository)
    _render_health_score(report)
    _render_health_breakdown(report)
    _render_risk_comparison(report)
    _render_quick_insights(report)
    _render_ai_doctor(report)
    _render_roadmap(report)
    _render_executive_summary(report)
    _render_findings(report.get("findings") or [])
    _render_analysis_coverage(report)


def main() -> None:
    st.session_state.setdefault("health_report", None)
    st.session_state.setdefault("analysis_error", None)

    _render_header()
    _show_backend_status()
    _render_repository_form()
    _render_analysis_error()

    report = st.session_state.get("health_report")
    if isinstance(report, dict):
        _render_report(report)


if __name__ == "__main__":
    main()
