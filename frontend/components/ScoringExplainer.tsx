export function ScoringExplainer() {
  return (
    <details className="scoring-explainer">
      <summary>How is this scored?</summary>
      <div className="scoring-explainer-content">
        <p>
          The overall score is a weighted average of five deterministic category
          scores. AI-generated summaries do not change the score.
        </p>
        <ul>
          <li>Code Quality: 25%</li>
          <li>Security: 30%</li>
          <li>Testing: 20%</li>
          <li>Dependencies: 15%</li>
          <li>Documentation: 10%</li>
        </ul>
        <p>
          Findings start with deductions of 25 for critical, 15 for high, 8 for
          medium, 3 for low, and 0 for informational findings. A non-zero
          score impact can override that severity default.
        </p>
        <p>
          Confidence scales a finding&apos;s deduction. Repeated findings from the
          same rule have diminishing impact: each occurrence contributes half as
          much as the previous one. Non-critical findings are also adjusted for
          analyzed code size; critical findings are not scaled down.
        </p>
        <p>
          Testing has structural caps when tests are missing, dependencies can
          lose points when more than half are loose, and documentation is based
          on observable repository files and metadata.
        </p>
      </div>
    </details>
  );
}
