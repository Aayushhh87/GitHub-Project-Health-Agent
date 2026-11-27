# Public demo deployment

This guide prepares the app for a small public demo with the frontend on
Vercel and the FastAPI backend on Render. Provider dashboard names and options
can change; verify each dashboard step against the current Vercel and Render
documentation.

## Prerequisites

- A GitHub repository containing this project.
- Accounts on Render and Vercel.
- A GitHub fine-grained personal access token for the backend.
- Optional: a Gemini API key if AI-generated narrative text is desired.

## Deploy the backend first

1. Push the repository to GitHub.
2. In Render, create a Blueprint or web service from the repository and use
   the included [`render.yaml`](./render.yaml).
3. Confirm the service root directory is `backend`.
4. Confirm the native Python runtime uses Python 3.11 or a compatible version
   required by [`backend/pyproject.toml`](./backend/pyproject.toml).
5. Configure these values in the Render dashboard. Keep secrets in the
   dashboard only:

   - `GITHUB_TOKEN`: a fine-grained token with read-only access to public
     repositories and no extra scopes.
   - `GEMINI_API_KEY`: optional; leave it unset for deterministic-only reports.
   - `ALLOWED_ORIGINS`: temporarily use the eventual Vercel origin, or update
     it after deploying the frontend.
   - `RATE_LIMIT_ENABLED=true`
   - `TRUST_PROXY=true`

6. Copy the resulting backend URL as `<BACKEND_URL>`.
7. Verify `<BACKEND_URL>/api/healthz` returns `{"status":"ok"}`.

The included start command is:

```text
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

## Deploy the frontend

1. In Vercel, import the GitHub repository.
2. Set the project root directory to `frontend`.
3. Set `NEXT_PUBLIC_API_BASE_URL` to the public Render service URL, for example
   `https://<your-service>.onrender.com` (no trailing slash). Do not use
   `localhost` or a Render private/internal hostname. This `NEXT_PUBLIC_`
   variable is included at build time, so redeploy Vercel after changing it.
   Alternatively, leave it unset and set `BACKEND_URL` to the same public
   Render URL; the frontend will use its same-origin `/api/*` rewrite.
4. Deploy the project.
5. Copy the resulting frontend URL as `<LIVE_URL>`.

Verify the current Vercel documentation for the exact dashboard labels and
whether a redeploy is required after changing environment variables.

## Finish CORS configuration

In Render, set:

```text
ALLOWED_ORIGINS=<LIVE_URL>
```

The Render Blueprint leaves this value for the dashboard because the Vercel
origin is specific to your deployment.
If using a custom domain, use the exact browser origin, including the scheme
and excluding a trailing path. Redeploy or restart the backend after changing
the variable, then open `<LIVE_URL>` again.

## Smoke-test checklist

- Open `<BACKEND_URL>/api/healthz` and confirm the status response.
- Open `<LIVE_URL>` and analyze one small public repository.
- Turn off the backend temporarily and confirm the sample report still works,
  if the sample report is enabled in the frontend.
- Confirm an invalid repository URL produces a readable error.
- Confirm repeated analysis requests eventually return a rate-limit message.
- Confirm the browser console does not report a CORS error.

## Cost and safety

- `GEMINI_API_KEY` is optional. Leave it unset for deterministic-only analysis.
- Keep `GITHUB_TOKEN` and `GEMINI_API_KEY` only in provider secret settings.
- The rate limiter is in-memory, per process, and resets when the service
  restarts. It is basic abuse protection, not a distributed quota system.
- The limits are configured with `RATE_LIMIT_PER_MINUTE` and
  `RATE_LIMIT_PER_HOUR`.
- If GitHub or Gemini quota is exhausted, check the corresponding provider
  quota page, confirm the token/key is valid, wait for the provider window to
  reset, and keep the public rate limits enabled.
- Free hosting may sleep when idle, so the first request can be slow.

## Rotating keys

1. Create a replacement key in GitHub or Gemini.
2. Update the provider dashboard secret without committing it.
3. Redeploy or restart the backend.
4. Revoke the old key at the provider.
5. Repeat the smoke test and confirm the old key is no longer active.

## Local verification

From the repository root:

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
```

Run the backend locally from `backend/`:

```bash
uvicorn app.main:app --reload --port 8000
```

Local development remains disabled for rate limiting unless
`RATE_LIMIT_ENABLED=true` is explicitly set.
