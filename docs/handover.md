# FinAgent-AI — Handover Guide (Phase 10)

Pakistan-calibrated fraud investigation platform for bank analysts.  
**Not an SBP/FMU-approved product.** STR drafts are preparation-only and never auto-submitted to FMU.

---

## What you are handing over

| Layer | Location | Notes |
|-------|----------|-------|
| Backend API | `backend/` | FastAPI modular monolith |
| Analyst UI | `frontend/` | React + Vite + Tailwind workbench |
| Docs | `docs/` | Architecture, data tiers, agents, security |
| ML artifacts | `ml/artifacts/` | Train locally; binaries are gitignored |
| Compose stack | `docker-compose.yml` | Postgres, Redis, API, frontend |

### Completed phases

1. Foundations & Pakistan redesign  
2. Schema, auth, API skeleton  
3. ML ops model (Tier C)  
4. Redis feature store  
5. Hybrid agents  
6. LangGraph orchestration + HITL interrupt  
7. STR draft HITL + audit  
8. Frontend workbench + Help guide  
9. Observability & security  
10. E2E tests + Docker + this handover  

---

## Quick start (Docker)

```powershell
cd C:\Users\Dell\Desktop\FinAgent-AI
copy .env.example .env   # if needed
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:8080 |
| API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

Demo logins (seeded automatically):

| Role | Email | Password |
|------|-------|----------|
| Analyst | analyst@example.com | ChangeMeAnalyst123! |
| Admin | admin@example.com | ChangeMeAdmin123! |

Optional: seed synthetic customers/transactions

```powershell
docker compose exec backend python -m scripts.seed_synthetic_demo
```

---

## Quick start (local, without full compose)

```powershell
# Infra
docker compose up -d postgres redis

# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed_users
python -m scripts.train_pk_ops   # if model.joblib missing
uvicorn app.main:app --reload --port 8000

# Frontend
cd ..\frontend
npm install
npm run dev
# http://127.0.0.1:5173
```

---

## End-to-end demo path

1. Sign in as analyst.  
2. **Transactions** → filter Raast / IBFT.  
3. **Investigations** → open a case → **Start investigation**.  
4. Walk the five questions (ML, agents, evidence, assessment, checklist).  
5. **STR Review** → approve / reject / edit / reinvestigate.  
6. Confirm `filing_status` remains `not_submitted`.  
7. Admin → `/api/v1/audit` shows `str.approve` (and ingest) events.

Automated E2E (needs Postgres + trained model):

```powershell
cd backend
.\.venv\Scripts\pytest -m e2e -q
# or:
python -m scripts.run_e2e
```

---

## Key product rules (do not break)

- STR preparation drafts only — **never** auto-file with FMU.  
- `STR_AUTO_SUBMIT` is forced false in settings.  
- Model score ≠ guilt; humans authorize dispositions.  
- Pakistan channels (Raast, IBFT, ATM, branchless, …) and PKR defaults.  
- Synthetic data labeled; no real CNIC/phone as ML features.  
- LLM context is injection-hardened; TI/notes treated as untrusted data.

---

## Ops & security knobs

See `.env.example`:

- `OTEL_ENABLED` + `OTEL_EXPORTER_OTLP_ENDPOINT` — OpenTelemetry  
- `LANGSMITH_TRACING` + `LANGSMITH_API_KEY` — optional LLM tracing  
- `RATE_LIMIT_*` — auth/ingest/API limits  
- `PROMPT_INJECTION_HARDENING` — keep true in production-like envs  
- `INVESTIGATION_RISK_THRESHOLD` — when ingest opens a case  

---

## Test map

| Suite | Command | Needs |
|-------|---------|-------|
| Unit / component | `pytest -q -m "not e2e"` | none beyond Python deps |
| E2E pipeline | `pytest -m e2e -q` | Postgres on configured URL + `pk_ops_xgb_v1` |
| Frontend build | `cd frontend && npm run build` | Node 20+ |

---

## Known limitations / next work

- LangGraph checkpointer is in-memory (process-local); production should use Postgres/Redis checkpointer.  
- Real LLM / live TI providers are stubbed to mock unless wired with keys.  
- Tier D bank ingest is interface-only.  
- Frontend is an analyst workbench, not a full bank SSO/IAM integration.  
- goAML XML live filing is explicitly out of scope.

---

## Repository

https://github.com/Shayan-hab/FinAgent-AI  

For architecture detail start with:

- [architecture.md](architecture.md)  
- [agent-workflow.md](agent-workflow.md)  
- [security.md](security.md)  
- [pakistan-banking-data.md](pakistan-banking-data.md)  
