import type { HealthReport } from "../types/report";
import { ScoreConfidenceNote } from "./ScoreConfidenceNote";
import { ScoreGauge } from "./ScoreGauge";

interface ReportHeaderProps {
  report: HealthReport;
}

export function ReportHeader({ report }: ReportHeaderProps) {
  return (
    <>
      <div className="report-heading">
        <div>
          <p className="eyebrow">Repository snapshot</p>
          <h2>
            {report.repository.owner}/{report.repository.name}
          </h2>
        </div>
        <div className="report-score">
          <ScoreGauge score={report.overall_score} />
          <ScoreConfidenceNote
            scoreLow={report.score_low}
            scoreHigh={report.score_high}
            coverageRatio={report.coverage_ratio}
          />
          <span className="status-badge">
            {report.overall_score != null
              ? `Score ${report.overall_score}`
              : "Read complete"}
          </span>
        </div>
      </div>
      <p className="report-summary">{report.summary}</p>
      {report.repository.description && (
        <p className="report-description">{report.repository.description}</p>
      )}
      <div className="repository-meta">
        <span>★ {report.repository.stars.toLocaleString()} stars</span>
        <span>⑂ {report.repository.forks.toLocaleString()} forks</span>
        <span>Branch: {report.repository.default_branch}</span>
      </div>
    </>
  );
}
