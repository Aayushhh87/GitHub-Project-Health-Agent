import { scoreToColorToken, scoreToLabel } from "../lib/format";
import type { CategoryScore } from "../types/report";

interface CategoryBarsProps {
  categories: CategoryScore[];
}

export function CategoryBars({ categories }: CategoryBarsProps) {
  return (
    <div className="category-bars" aria-label="Category scores">
      {categories.map((category) => {
        const score = category.score == null ? 0 : Math.min(100, Math.max(0, category.score));
        const colorToken = scoreToColorToken(category.score);

        return (
          <div className="category-bar-row" key={category.category}>
            <div className="category-bar-label">
              <span>{category.category}</span>
              <strong>{category.score != null ? category.score : "—"}</strong>
            </div>
            <div className="category-bar-track" aria-hidden="true">
              <span
                className={`category-bar-fill category-bar-fill-${colorToken}`}
                style={{ width: `${score}%` }}
              />
            </div>
            <small>{category.score == null ? category.status.replace("_", " ") : scoreToLabel(category.score)}</small>
          </div>
        );
      })}
    </div>
  );
}
