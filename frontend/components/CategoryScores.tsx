import type { CategoryScore } from "../types/report";
import { CategoryBars } from "./CategoryBars";

interface CategoryScoresProps {
  categories: CategoryScore[];
}

export function CategoryScores({ categories }: CategoryScoresProps) {
  return (
    <section className="category-score-section">
      <div className="findings-heading">
        <h3>Category scores</h3>
      </div>
      <CategoryBars categories={categories} />
    </section>
  );
}
