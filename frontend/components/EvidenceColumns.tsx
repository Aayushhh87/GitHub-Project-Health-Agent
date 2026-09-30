import type { HealthReport } from "../types/report";
import { LanguageBar } from "./LanguageBar";

interface EvidenceColumnsProps {
  report: HealthReport;
}

export function EvidenceColumns({ report }: EvidenceColumnsProps) {
  const analyzedFiles = report.files.filter((file) => !file.skipped);

  return (
    <div className="evidence-columns">
      <div>
        <h3>Detected languages</h3>
        <LanguageBar languages={report.languages} />
      </div>
      <div>
        <h3>Analyzed file paths</h3>
        {analyzedFiles.length > 0 ? (
          <ul className="file-list">
            {analyzedFiles.map((file) => (
              <li key={file.path}>{file.path}</li>
            ))}
          </ul>
        ) : (
          <p className="muted">No files were available for analysis.</p>
        )}
      </div>
    </div>
  );
}
