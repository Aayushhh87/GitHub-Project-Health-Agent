"use client";

import { FormEvent, useState } from "react";

import { CategoryScores } from "../components/CategoryScores";
import { DependencyCard } from "../components/DependencyCard";
import { EvidenceColumns } from "../components/EvidenceColumns";
import { FindingsList } from "../components/FindingsList";
import { InsightsPanel } from "../components/InsightsPanel";
import { ReportHeader } from "../components/ReportHeader";
import { RepositoryStats } from "../components/RepositoryStats";
import { ScoringExplainer } from "../components/ScoringExplainer";
import { TestingCard } from "../components/TestingCard";
import { TopFixes } from "../components/TopFixes";
import { VerdictBanner } from "../components/VerdictBanner";
import { analyzeRepository } from "../lib/api";
import type { HealthReport } from "../types/report";

const examples = [
  "https://github.com/torvalds/linux",
  "https://github.com/vercel/next.js",
];

export default function Home() {
  const [repositoryUrl, setRepositoryUrl] = useState("");
  const [report, setReport] = useState<HealthReport | null>(null);
  const [error, setError] = useState("");
  const [validationError, setValidationError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isSample, setIsSample] = useState(false);

  function isGitHubRepositoryUrl(value: string): boolean {
    try {
      const url = new URL(value.trim());
      const pathParts = url.pathname.split("/").filter(Boolean);
      const repository = pathParts[1]?.replace(/\.git$/, "");

      return (
        (url.protocol === "https:" || url.protocol === "http:") &&
        (url.hostname === "github.com" || url.hostname === "www.github.com") &&
        pathParts.length === 2 &&
        Boolean(pathParts[0] && repository)
      );
    } catch {
      return false;
    }
  }

  async function submitRepository(url: string) {
    setError("");
    setReport(null);
    setIsSample(false);
    setIsLoading(true);
    try {
      setReport(await analyzeRepository(url));
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Something went wrong.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedUrl = repositoryUrl.trim();

    if (!isGitHubRepositoryUrl(trimmedUrl)) {
      setValidationError(
        "Enter a valid GitHub repository URL, such as github.com/owner/repository.",
      );
      return;
    }

    setValidationError("");
    void submitRepository(trimmedUrl);
  }

  async function loadSampleReport() {
    setError("");
    setReport(null);
    setIsSample(false);
    setIsLoading(true);
    try {
      const response = await fetch("/sample-report.json");
      if (!response.ok) {
        throw new Error("The sample report could not be loaded.");
      }
      setReport((await response.json()) as HealthReport);
      setIsSample(true);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "The sample report could not be loaded.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="page-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            GH
          </span>
          <span>Project Health Agent</span>
        </div>
        <span className="phase-chip">v0.1</span>
      </header>

      <section className="hero">
        <p className="eyebrow">Evidence before opinion</p>
        <h1>See how healthy a project really is.</h1>
        <p className="hero-copy">
          Enter a public GitHub repository to collect its metadata, structure, and
          deterministic quality, security, dependency, and test evidence without
          executing anything locally.
        </p>

        <form className="analyze-form" onSubmit={handleSubmit}>
          <label htmlFor="repository-url">GitHub repository URL</label>
          <div className="input-row">
            <input
              id="repository-url"
              type="url"
              value={repositoryUrl}
              onChange={(event) => {
                setRepositoryUrl(event.target.value);
                if (validationError) {
                  setValidationError("");
                }
              }}
              placeholder="https://github.com/owner/repository"
              required
              aria-invalid={Boolean(validationError)}
              aria-describedby={validationError ? "repository-url-error" : undefined}
            />
            <button type="submit" disabled={isLoading}>
              {isLoading ? "Reading repository…" : "Analyze repository"}
            </button>
            <button
              className="secondary-button"
              type="button"
              disabled={isLoading}
              onClick={() => void loadSampleReport()}
            >
              View sample report
            </button>
          </div>
          {validationError && (
            <p className="field-error" id="repository-url-error">
              {validationError}
            </p>
          )}
          <div className="form-footer">
            <span>Public repositories only</span>
            <span>Nothing is cloned locally</span>
          </div>
        </form>

        <div className="examples" aria-label="Example repositories">
          <span>Try an example</span>
          {examples.map((example) => (
            <button
              key={example}
              type="button"
              onClick={() => setRepositoryUrl(example)}
            >
              {example.replace("https://github.com/", "")}
            </button>
          ))}
        </div>
      </section>

      {error && (
        <div className="error-message" role="alert">
          <span className="error-icon" aria-hidden="true">!</span>
          <div>
            <strong>We couldn’t analyze that repository.</strong>
            <p>{error}</p>
            {error.toLowerCase().includes("rate limit") && (
              <small>
                A backend <code>GITHUB_TOKEN</code> can increase GitHub API limits.
              </small>
            )}
          </div>
          <button type="button" onClick={() => void submitRepository(repositoryUrl.trim())}>
            Try again
          </button>
        </div>
      )}

      {isLoading && (
        <section className="report report-loading" aria-live="polite" aria-busy="true">
          <div className="loading-status">
            <span className="loading-spinner" aria-hidden="true" />
            <div>
              <strong>Reading repository…</strong>
              <p>Collecting metadata, structure, and quality evidence.</p>
            </div>
          </div>
          <div className="skeleton skeleton-heading" />
          <div className="skeleton skeleton-copy" />
          <div className="skeleton-grid">
            <div className="skeleton" />
            <div className="skeleton" />
            <div className="skeleton" />
          </div>
        </section>
      )}

      {report && !isLoading && (
        <section className="report" aria-live="polite">
          {isSample && <p className="sample-label">Sample data</p>}
          <VerdictBanner
            overallScore={report.overall_score}
            categories={report.category_scores}
          />
          <ReportHeader report={report} />
          <RepositoryStats report={report} />
          <CategoryScores categories={report.category_scores} />
          <TopFixes
            findings={report.findings}
            overallScore={report.overall_score}
          />
          <ScoringExplainer />
          <FindingsList findings={report.findings} />
          <details className="detailed-evidence">
            <summary>Show detailed evidence</summary>
            <EvidenceColumns report={report} />
            <div className="analysis-metadata">
              <DependencyCard report={report} />
              <TestingCard report={report} />
            </div>
            <InsightsPanel report={report} />
          </details>
        </section>
      )}
      <footer className="site-footer">
        <span>Built for evidence-led project health checks.</span>
        <a
          href="https://github.com/Aayushhh87/GitHub-Project-Health-Agent"
          target="_blank"
          rel="noreferrer"
        >
          View on GitHub
        </a>
      </footer>
    </main>
  );
}
