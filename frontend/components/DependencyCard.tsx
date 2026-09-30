import type { HealthReport } from "../types/report";

interface DependencyCardProps {
  report: HealthReport;
}

export function DependencyCard({ report }: DependencyCardProps) {
  return (
    <article>
      <h3>Dependencies</h3>
      <p>
        {report.dependencies.has_dependency_management
          ? `${report.dependencies.dependency_count ?? "Unknown"} dependencies across ${report.dependencies.ecosystems.join(", ")}.`
          : "No supported dependency management detected."}
      </p>
      <small>
        Manifests: {report.dependencies.manifests.join(", ") || "none"}
        <br />
        Lockfiles: {report.dependencies.lockfiles.join(", ") || "none"}
      </small>
    </article>
  );
}
