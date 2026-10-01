# Deterministic scoring

The backend uses deterministic scoring version `2.0`. The same
`RepositorySnapshot` always produces the same category scores, overall score,
score range, and breakdown, regardless of finding input order.

## Category scores

The five category scores are weighted as follows:

| Category | Weight |
| --- | ---: |
| Code Quality | 0.25 |
| Security | 0.30 |
| Testing | 0.20 |
| Dependencies | 0.15 |
| Documentation | 0.10 |

The overall score is the weighted sum of those category scores, rounded to one
decimal place and clamped to `0..100`.

## Finding deductions

Findings are grouped by severity and normalized rule title. The base deduction
comes from severity:

| Severity | Base deduction |
| --- | ---: |
| Critical | 25 |
| High | 15 |
| Medium | 8 |
| Low | 3 |
| Info | 0 |

An explicit non-zero `score_impact` overrides the severity default. The
deduction is multiplied by finding confidence and then receives diminishing
returns within its rule group:

```text
raw_deduction = base_deduction * confidence * 0.5^occurrence_index
```

Non-critical deductions also receive a size factor based on analyzed lines of
code:

```text
size_factor = clamp(sqrt(3000 / max(analyzed_loc, 1)), 0.15, 1.0)
applied_deduction = raw_deduction * size_factor
```

Critical findings are never reduced by the size factor. INFO findings are
neutral. Each category score is `100 - total_applied_deduction`, clamped to
`0..100`.

Testing retains structural caps: repositories without detected tests are capped
at 40, and repositories with no test files or framework evidence are capped at
55. Dependency management can reduce the dependency score when more than half
of declared dependencies are loose. Documentation is based on observable
repository files and metadata.

## Score range and coverage

The API returns `score_low` and `score_high` as an uncertainty range around the
headline score. Coverage is:

```text
coverage_ratio = files_analyzed / max(1, files_analyzed + files_skipped)
```

The range half-width is:

```text
clamp(2 + 25 * (1 - coverage_ratio), 2, 25)
```

Truncated analyses add three points to the half-width, with the final width
still capped at 25. Both range endpoints are clamped to `0..100`. A full
analysis therefore has a minimum two-point half-width, while skipped or
truncated files make the uncertainty explicit without changing the headline
score.

The API also exposes `analyzed_loc`, `size_factor`, and up to ten deterministic
per-category rule contributors in `score_breakdown`.

## Examples

- A fully analyzed clean repository can score near 98.5, with a range of
  approximately 96.5–100.
- Repeating the same high-severity rule does not subtract 15 points for every
  occurrence; later occurrences contribute 7.5, 3.75, and so on before size
  scaling.
- The same ten high-severity findings receive a smaller non-critical deduction
  in a 50,000-line repository than in a 500-line repository.
- If half of the files are skipped, the headline score is unchanged but the
  range widens to reflect reduced evidence coverage.
