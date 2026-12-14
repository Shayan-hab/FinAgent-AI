# FinAgent-AI Frontend

React + TypeScript + Vite + Tailwind analyst workbench.

## Pages

- Login
- Dashboard
- Transactions (Pakistan channel filters)
- Investigations (five-question case view)
- STR Review (HITL actions)
- Help / product guide

## Develop

```bash
npm install
npm run dev
```

App: http://127.0.0.1:5173 (proxies `/api` → `http://localhost:8000`)

## Production image

Built by root `docker compose` via `frontend/Dockerfile` (nginx serves the SPA and proxies API calls).
