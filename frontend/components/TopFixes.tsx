import type { Finding, Severity } from "../types/report";

interface TopFixesProps {
  findings: Finding[];
  overallScore: number | null;
}

interface FixGroup {
  category: string;
  title: string;
  impact: number;
  occurrences: number;
  severity: Severity;
  recommendation: string | null;
}

const severityRank: Record<Severity, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
  info: 4,
};

function formatImpact(impact: number): string {
  return Number.isInteger(impact) ? String(impact) : impact.toFixed(1);
}

export function TopFixes({ findings, overallScore }: TopFixesProps) {
  const groups = new Map<string, FixGroup>();

  for (const finding of findings) {
    const impact = finding.score_impact ?? 0;
    if (!Number.isFinite(impact) || impact <= 0) {
      continue;
    }

    const key = `${finding.category}\u0000${finding.title}`;
    const existing = groups.get(key);
    if (!existing) {
      groups.set(key, {
        category: finding.category,
        title: finding.title,
        impact,
        occurrences: 1,
        severity: finding.severity,
        recommendation: finding.recommendation ?? null,
      });
      continue;
    }

    existing.impact += impact;
    existing.occurrences += 1;
    if (severityRank[finding.severity] < severityRank[existing.severity]) {
      existing.severity = finding.severity;
    }
    if (!existing.recommendation && finding.recommendation) {
      existing.recommendation = finding.recommendation;
    }
  }

  const topFixes = [...groups.values()]
    .sort(
      (left, right) =>
        right.impact - left.impact ||
        severityRank[left.severity] - severityRank[right.severity] ||
        right.occurrences - left.occurrences ||
        left.title.localeCompare(right.title),
    )
    .slice(0, 3);

  if (topFixes.length === 0) {
    return overallScore != null && overallScore >= 85 ? (
      <section className="top-fixes">
        <h3>No major fixes needed</h3>
      </section>
    ) : null;
  }

  return (
    <section className="top-fixes" aria-labelledby="top-fixes-heading">
      <div className="findings-heading">
        <div>
          <p className="eyebrow">Start here</p>
          <h3 id="top-fixes-heading">Fix these first</h3>
        </div>
        <a className="text-link" href="#findings">
          View all findings
        </a>
      </div>
      <ol className="top-fix-list">
        {topFixes.map((fix) => (
          <li key={`${fix.category}-${fix.title}`}>
            <div className="top-fix-heading">
              <strong>{fix.title}</strong>
              <span className={`severity severity-${fix.severity}`}>{fix.severity}</span>
            </div>
            <p className="top-fix-meta">
              {fix.category} · {fix.occurrences} occurrence
              {fix.occurrences === 1 ? "" : "s"}
            </p>
            {fix.recommendation && <p className="top-fix-recommendation">{fix.recommendation}</p>}
            <p className="top-fix-impact">
              Estimated gain: up to +{formatImpact(fix.impact)} points in {fix.category}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}
