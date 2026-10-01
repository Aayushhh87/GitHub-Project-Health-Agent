# Contributing

## Local development

Run the backend from `backend/`:

```powershell
uvicorn app.main:app --reload --port 8000
```

Run backend tests from the repository root:

```powershell
$env:PYTHONPATH="backend"
python -m pytest backend/tests -q
```

Run the frontend from `frontend/`:

```powershell
npm run dev
```

Frontend checks:

```powershell
npm run typecheck
npm run build
```

## Branches and pull requests

- Use a short, descriptive branch name such as `fix/report-loading`.
- Keep pull requests focused and explain the user-visible impact.
- Include the checks you ran and call out any known limitations.
- Do not commit secrets, local environment files, generated output, or dependency lockfile changes unrelated to the contribution.
