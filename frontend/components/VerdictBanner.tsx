import { getVerdict } from "../lib/format";
import type { CategoryScore } from "../types/report";

interface VerdictBannerProps {
  overallScore: number | null;
  categories: CategoryScore[];
}

export function VerdictBanner({
  overallScore,
  categories,
}: VerdictBannerProps) {
  const verdict = getVerdict(overallScore, categories);

  return (
    <section
      className={`verdict-banner verdict-banner-${verdict.colorToken}`}
      aria-label="Overall project verdict"
    >
      <p className="eyebrow">At a glance</p>
      <strong>{verdict.label}</strong>
      <p>{verdict.sentence}</p>
    </section>
  );
}
