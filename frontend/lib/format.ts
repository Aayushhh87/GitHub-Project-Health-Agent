import type { CategoryScore } from "../types/report";

export function scoreToLabel(score: number | null | undefined): string {
  if (score == null) {
    return "N/A";
  }

  if (score >= 85) {
    return "Excellent";
  }

  if (score >= 70) {
    return "Good";
  }

  if (score >= 50) {
    return "Fair";
  }

  return "Needs work";
}

export interface Verdict {
  label: string;
  sentence: string;
  colorToken: string;
}

function formatScore(score: number): string {
  return Number.isInteger(score) ? String(score) : score.toFixed(1);
}

function categoryNames(
  categories: CategoryScore[],
  direction: "highest" | "lowest",
): string | null {
  const scored = categories.filter(
    (category) => category.score != null && Number.isFinite(category.score),
  );

  if (scored.length === 0) {
    return null;
  }

  const target = scored.reduce((best, category) => {
    if (direction === "highest") {
      return category.score! > best.score! ? category : best;
    }
    return category.score! < best.score! ? category : best;
  });
  const names = scored
    .filter((category) => category.score === target.score)
    .map((category) => category.category)
    .filter(Boolean);

  if (names.length === 0) {
    return null;
  }
  if (names.length === 1) {
    return names[0];
  }
  if (names.length === 2) {
    return `${names[0]} and ${names[1]}`;
  }
  return `${names.slice(0, -1).join(", ")}, and ${names[names.length - 1]}`;
}

export function getVerdict(
  overallScore: number | null | undefined,
  categories: CategoryScore[] = [],
): Verdict {
  if (overallScore == null || !Number.isFinite(overallScore)) {
    return {
      label: "Not enough data",
      sentence: "Not enough data to determine the strongest and weakest categories.",
      colorToken: "neutral",
    };
  }

  const label = scoreToLabel(overallScore);
  const strongest = categoryNames(categories, "highest");
  const weakest = categoryNames(categories, "lowest");
  const categorySentence =
    strongest && weakest
      ? ` Strongest: ${strongest}. Weakest: ${weakest}.`
      : " Category comparisons are unavailable.";

  return {
    label,
    sentence: `${label} overall (${formatScore(overallScore)}/100).${categorySentence}`,
    colorToken: scoreToColorToken(overallScore),
  };
}

export function scoreToColorToken(score: number | null | undefined): string {
  if (score == null) {
    return "neutral";
  }

  if (score >= 85) {
    return "excellent";
  }

  if (score >= 70) {
    return "good";
  }

  if (score >= 50) {
    return "fair";
  }

  return "needs-work";
}

export function bytesToReadable(bytes: number | null | undefined): string {
  if (bytes == null || !Number.isFinite(bytes)) {
    return "N/A";
  }

  if (Math.abs(bytes) < 1024) {
    return `${bytes} B`;
  }

  if (Math.abs(bytes) < 1024 * 1024) {
    return `${Math.round(bytes / 1024)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
