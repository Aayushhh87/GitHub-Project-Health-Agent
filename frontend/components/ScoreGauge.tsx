import { scoreToColorToken, scoreToLabel } from "../lib/format";

interface ScoreGaugeProps {
  score: number | null;
}

export function ScoreGauge({ score }: ScoreGaugeProps) {
  const normalizedScore = score == null ? 0 : Math.min(100, Math.max(0, score));
  const circumference = 2 * Math.PI * 44;
  const dashOffset = circumference - (normalizedScore / 100) * circumference;
  const label = scoreToLabel(score);
  const colorToken = scoreToColorToken(score);

  return (
    <div className={`score-gauge score-gauge-${colorToken}`} aria-label={`Overall score: ${score == null ? "not available" : `${score} out of 100, ${label}`}`}>
      <svg className="score-gauge-svg" viewBox="0 0 100 100" role="img" aria-hidden="true">
        <circle className="score-gauge-track" cx="50" cy="50" r="44" />
        <circle
          className="score-gauge-progress"
          cx="50"
          cy="50"
          r="44"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
        />
      </svg>
      <span className="score-gauge-value">{score == null ? "N/A" : score}</span>
      <span className="score-gauge-label">{label}</span>
    </div>
  );
}
