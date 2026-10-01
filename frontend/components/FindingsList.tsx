"use client";

import { useMemo, useState } from "react";

import type { Finding, Severity } from "../types/report";

interface FindingsListProps {
  findings: Finding[];
}

const severityOrder: Severity[] = ["critical", "high", "medium", "low", "info"];
const severityFilters: Array<"all" | Severity> = ["all", ...severityOrder];
const pageSize = 20;

export function FindingsList({ findings }: FindingsListProps) {
  const [severityFilter, setSeverityFilter] = useState<"all" | Severity>("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [visibleCount, setVisibleCount] = useState(pageSize);

  const categories = useMemo(
    () => [...new Set(findings.map((finding) => finding.category))].sort(),
    [findings],
  );

  const severityCounts = useMemo(
    () =>
      severityOrder.reduce(
        (counts, severity) => ({
          ...counts,
          [severity]: findings.filter((finding) => finding.severity === severity).length,
        }),
        {} as Record<Severity, number>,
      ),
    [findings],
  );

  const filteredFindings = useMemo(
    () =>
      findings
        .filter(
          (finding) =>
            (severityFilter === "all" || finding.severity === severityFilter) &&
            (categoryFilter === "all" || finding.category === categoryFilter),
        )
        .sort(
          (left, right) =>
            severityOrder.indexOf(left.severity) - severityOrder.indexOf(right.severity),
        ),
    [categoryFilter, findings, severityFilter],
  );

  const visibleFindings = filteredFindings.slice(0, visibleCount);

  function updateSeverityFilter(filter: "all" | Severity) {
    setSeverityFilter(filter);
    setVisibleCount(pageSize);
  }

  function updateCategoryFilter(category: string) {
    setCategoryFilter(category);
    setVisibleCount(pageSize);
  }

  return (
    <div className="findings" id="findings">
      <div className="findings-heading">
        <h3>Quality and security findings</h3>
        <span>{findings.length} detected</span>
      </div>
      {findings.length > 0 && (
        <div className="finding-filters">
          <div className="severity-filters" aria-label="Filter findings by severity">
            {severityFilters.map((severity) => {
              const count = severity === "all" ? findings.length : severityCounts[severity];
              const label = severity === "all" ? "All" : severity;

              return (
                <button
                  className={severityFilter === severity ? "filter-chip active" : "filter-chip"}
                  key={severity}
                  type="button"
                  aria-pressed={severityFilter === severity}
                  onClick={() => updateSeverityFilter(severity)}
                >
                  {label} <span>{count}</span>
                </button>
              );
            })}
          </div>
          <label className="category-filter">
            <span>Category</span>
            <select
              value={categoryFilter}
              onChange={(event) => updateCategoryFilter(event.target.value)}
            >
              <option value="all">All categories</option>
              {categories.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
      {findings.length === 0 ? (
        <p className="muted">No quality or security findings were detected.</p>
      ) : filteredFindings.length === 0 ? (
        <p className="muted">No findings match the selected filters.</p>
      ) : (
        <>
          <ul className="finding-list">
            {visibleFindings.map((finding, index) => (
              <li key={`${finding.title}-${finding.file}-${finding.line}-${index}`}>
                <details>
                  <summary>
                    <span className="finding-summary">
                      <strong>{finding.title}</strong>
                      <span className={`severity severity-${finding.severity}`}>
                        {finding.severity}
                      </span>
                    </span>
                    <span className="finding-location">
                      {finding.file ?? "Repository"}
                      {finding.line ? `:${finding.line}` : ""}
                    </span>
                  </summary>
                  <div className="finding-details">
                    <p>{finding.category}</p>
                    <p>{finding.description}</p>
                    {finding.evidence.map((evidence) => (
                      <code key={evidence}>{evidence}</code>
                    ))}
                    {finding.recommendation && <small>{finding.recommendation}</small>}
                  </div>
                </details>
              </li>
            ))}
          </ul>
          {visibleCount < filteredFindings.length && (
            <button
              className="show-more-button"
              type="button"
              onClick={() => setVisibleCount((count) => count + pageSize)}
            >
              Show more ({filteredFindings.length - visibleCount} remaining)
            </button>
          )}
        </>
      )}
    </div>
  );
}
