# FinAgent-AI Frontend (Phase 8)

React + TypeScript + Vite + Tailwind analyst workbench.

## Pages

- **Login** — JWT auth against `/api/v1/auth`
- **Dashboard** — live Postgres aggregates
- **Transactions** — Pakistan channel filters (Raast, IBFT, ATM, …)
- **Investigations** — five-question case view + start LangGraph agents
- **STR Review** — draft HITL (approve / reject / edit / reinvestigate / escalate / inconclusive)

STR language only (not SAR). Drafts are never auto-submitted to FMU.

## Develop

```powershell
cd frontend
npm install
npm run dev
```

App: http://localhost:5173  
API proxy: `/api` → `http://localhost:8000`

Demo analyst: `analyst@example.com` / `ChangeMeAnalyst123!`

Optional: set `VITE_API_BASE=http://localhost:8000/api/v1` if not using the Vite proxy.

## Build

```powershell
npm run build
```
