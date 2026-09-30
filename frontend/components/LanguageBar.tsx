interface LanguageBarProps {
  languages: Record<string, number>;
}

const languageColors = ["#213b4a", "#d65c3b", "#2f7151", "#87651b", "#7b5ea7", "#4f86a8"];

export function LanguageBar({ languages }: LanguageBarProps) {
  const entries = Object.entries(languages).filter(([, count]) => count > 0);
  const total = entries.reduce((sum, [, count]) => sum + count, 0);

  if (total === 0) {
    return <p className="muted">No recognized source extensions found.</p>;
  }

  return (
    <div className="language-visualization">
      <div className="language-bar" aria-label="Language distribution">
        {entries.map(([language, count], index) => (
          <span
            className="language-segment"
            key={language}
            style={{
              backgroundColor: languageColors[index % languageColors.length],
              width: `${(count / total) * 100}%`,
            }}
            title={`${language}: ${count}`}
          />
        ))}
      </div>
      <ul className="language-legend">
        {entries.map(([language, count], index) => (
          <li key={language}>
            <span
              className="language-swatch"
              style={{ backgroundColor: languageColors[index % languageColors.length] }}
              aria-hidden="true"
            />
            <span>{language}</span>
            <strong>{count}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
