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
