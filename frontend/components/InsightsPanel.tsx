import type { HealthReport } from "../types/report";

interface InsightsPanelProps {
  report: HealthReport;
}

export function InsightsPanel({ report }: InsightsPanelProps) {
  return (
    <>
      {(report.strengths?.length ||
        report.weaknesses?.length ||
        report.architecture_insight ||
        report.documentation_insight) && (
        <div className="analysis-metadata">
          {report.strengths && report.strengths.length > 0 && (
            <article>
              <h3>Strengths</h3>
              <ul>
                {report.strengths.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
          )}
          {report.weaknesses && report.weaknesses.length > 0 && (
            <article>
              <h3>Weaknesses</h3>
              <ul>
                {report.weaknesses.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
          )}
          {report.architecture_insight && (
            <article>
              <h3>Architecture insight</h3>
              <p>{report.architecture_insight}</p>
            </article>
          )}
          {report.documentation_insight && (
            <article>
              <h3>Documentation insight</h3>
              <p>{report.documentation_insight}</p>
            </article>
          )}
        </div>
      )}
      {report.recommendations.length > 0 && (
        <div className="findings">
          <div className="findings-heading">
            <h3>Recommendations</h3>
          </div>
          <ul className="finding-list">
            {report.recommendations.map((item) => (
              <li key={item}>
                <p>{item}</p>
              </li>
            ))}
          </ul>
        </div>
      )}
      <div className="next-step">
        <span className="step-index">01</span>
        <div>
          <strong>
            {report.ai_enabled
              ? "AI synthesis and scoring complete"
              : "Deterministic scoring complete"}
          </strong>
          <p>
            Category scores are calculated from severity-weighted findings.
            Architecture insight does not affect the overall score.
            {report.ai_enabled
              ? ""
              : " Set GEMINI_API_KEY to enable AI narrative synthesis."}
          </p>
        </div>
      </div>
    </>
  );
}
