import type { HealthReport } from "../types/report";

interface RepositoryStatsProps {
  report: HealthReport;
}

export function RepositoryStats({ report }: RepositoryStatsProps) {
  return (
    <div className="stats-grid">
      <article className="stat">
        <span>Total files</span>
        <strong>{report.statistics.total_files_found.toLocaleString()}</strong>
      </article>
      <article className="stat">
        <span>Analyzed</span>
        <strong>{report.statistics.files_analyzed.toLocaleString()}</strong>
      </article>
      <article className="stat">
        <span>Skipped</span>
        <strong>{report.statistics.files_skipped.toLocaleString()}</strong>
      </article>
      <article className="stat">
        <span>Source size</span>
        <strong>
          {Math.round(report.statistics.total_source_size / 1024).toLocaleString()}{" "}
          KB
        </strong>
      </article>
    </div>
  );
}
