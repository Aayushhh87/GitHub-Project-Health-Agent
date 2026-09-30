import type { HealthReport } from "../types/report";

interface TestingCardProps {
  report: HealthReport;
}

export function TestingCard({ report }: TestingCardProps) {
  return (
    <article>
      <h3>Automated tests</h3>
      <p>
        {report.testing.tests_detected
          ? `${report.testing.test_file_count} test file${report.testing.test_file_count === 1 ? "" : "s"} detected.`
          : "No automated tests detected."}
      </p>
      <small>
        Frameworks: {report.testing.frameworks.join(", ") || "none detected"}
        <br />
        Directories: {report.testing.test_directories.join(", ") || "none detected"}
      </small>
    </article>
  );
}
