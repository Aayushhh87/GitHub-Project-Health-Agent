interface ScoreConfidenceNoteProps {
  scoreLow?: number | null;
  scoreHigh?: number | null;
  coverageRatio?: number | null;
}

export function ScoreConfidenceNote({
  scoreLow,
  scoreHigh,
  coverageRatio,
}: ScoreConfidenceNoteProps) {
  const hasRange = scoreLow != null && scoreHigh != null;
  const hasCoverage = coverageRatio != null;

  if (!hasRange && !hasCoverage) {
    return null;
  }

  return (
    <p className="score-confidence-note" aria-label="Score confidence">
      {hasRange
        ? `Estimated range: ${scoreLow}–${scoreHigh}`
        : "Estimated range unavailable"}
      {hasCoverage && (
        <span>
          {" "}
          · {Math.round(Math.max(0, Math.min(1, coverageRatio)) * 100)}% analyzed
        </span>
      )}
    </p>
  );
}
