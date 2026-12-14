# Contributing to FinAgent-AI

Thanks for helping improve FinAgent-AI.

## Ground rules

- Keep STR drafts preparation-only — never add FMU auto-submit paths.
- Prefer deterministic SQL/Python agents for evidence; use LLMs only where language helps.
- Do not commit secrets, `.env` files, or real customer data.
- Label synthetic records clearly (`is_synthetic`).
- Prefer small, focused pull requests with tests.

## Development setup

Follow the **Quick start** section in [README.md](README.md).

## Tests

```bash
cd backend
pytest -q -m "not e2e"
```

Run E2E only when Postgres is available and `pk_ops_xgb_v1` is trained:

```bash
pytest -q -m e2e
```

Frontend:

```bash
cd frontend
npm run build
```

## Code style

- Backend: typed Python, FastAPI patterns already used in `backend/app`
- Frontend: TypeScript + existing layout/design tokens in `frontend/src/index.css`
- Docs: update `docs/` when behavior or APIs change

## Pull requests

1. Describe the problem and solution briefly.
2. Note any security or compliance impact.
3. Include test evidence (`pytest` / screenshots for UI).
