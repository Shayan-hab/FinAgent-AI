# FinAgent-AI

**Pakistan-calibrated, evidence-driven multi-agent fraud investigation platform**

Built for banks and DFIs operating in Pakistan — Raast, 1LINK/IBFT, branchless banking, ATM/POS, and related channels — with **STR preparation drafts** (FMU/goAML-informed), not a US SAR clone with PKR pasted on.

The platform answers five questions on every suspicious case:

1. Why did the ML model flag this transaction?  
2. What did each investigation agent discover?  
3. What evidence supports or contradicts suspicion?  
4. Why did the system reach its assessment?  
5. What should the analyst review before deciding?

---

## Current status: Phase 9 observability & security

| Check | Result |
|-------|--------|
| Backend + auth + ML | Phases 2–3 complete |
| Redis feature store | Versioned keys, TTL, DB fallback, invalidation |
| Hybrid agents + LangGraph | Phases 5–6 |
| STR drafts + HITL | Phase 7 |
| Frontend workbench | Phase 8 |
| Observability & security | Phase 9 — OTel (optional), LangSmith flag, PII masking, rate limits, prompt-injection hardening |
| Regulatory claim | **None** — not SBP/FMU approved |

### Phase 3 — train & verify

```powershell
cd C:\Users\Dell\Desktop\FinAgent-AI\backend
.\.venv\Scripts\Activate.ps1
python -m scripts.train_pk_ops
python -m scripts.seed_synthetic_demo
# optional research model:
# python -m scripts.download_paysim
# python -m scripts.train_paysim
uvicorn app.main:app --reload --port 8000
```

### Phase 2 — run locally

```powershell
# 1) Start Postgres + Redis (Docker Desktop must be running)
cd C:\Users\Dell\Desktop\FinAgent-AI
docker compose up -d postgres redis   # Postgres on host port 5433

# 2) Backend venv + migrate + seed
cd backend
.\.venv\Scripts\Activate.ps1   # or: python -m venv .venv && pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed_users
uvicorn app.main:app --reload --port 8000

# 3) Checks
# GET http://localhost:8000/health
# GET http://localhost:8000/docs
# POST /api/v1/auth/login  admin@example.com / ChangeMeAdmin123!
```

Or full stack: `docker compose up --build` (runs migrate + seed + API).

### Phase 8 — frontend workbench

```powershell
cd C:\Users\Dell\Desktop\FinAgent-AI\frontend
npm install
npm run dev
# http://localhost:5173  (proxies /api → :8000)
# Login: analyst@example.com / ChangeMeAnalyst123!
```

### Core docs

| Doc | Purpose |
|-----|---------|
| [feasibility-study.md](docs/feasibility-study.md) | What we will / will not build |
| [pakistan-banking-data.md](docs/pakistan-banking-data.md) | Tiers A–D, licenses, generator, features |
| [architecture.md](docs/architecture.md) | Modular monolith + hybrid agents |
| [agent-workflow.md](docs/agent-workflow.md) | LangGraph + rules + STR |
| [database-design.md](docs/database-design.md) | PK schema |
| [api-design.md](docs/api-design.md) | REST contracts |
| [ml-pipeline.md](docs/ml-pipeline.md) | Ops vs research models |
| [development-roadmap.md](docs/development-roadmap.md) | Phases 2–10 |
| [security.md](docs/security.md) | Security + disclaimers |

**Next:** Phase 10 (E2E tests + Docker + handover) or request changes.

---

## Feasibility snapshot

| Approach | Decision |
|----------|----------|
| Hybrid agents (code/SQL first; LLM for coordinator/correlation assist/STR) | **Adopted** |
| Progressive ML: international → PK-calibrated → bank-specific | **Adopted** |
| Tier C PK synthetic graph as E2E + ops ML default (until Tier D) | **Adopted** |
| Separate PaySim research pipeline (not merged) | **Adopted** |
| Bank ingest path so a real bank can train/swap its own model | **Adopted** (interface in v1) |
| Blind-merge PaySim+IEEE+BankSim+MoMTSim | **Rejected** |
| SBP aggregates as txn training rows | **Rejected** (calibration only) |
| Auto-submit STR to FMU | **Rejected** |
| IEEE-CIS as primary PK model | **Rejected** (optional weak-fit benchmark) |
| BankSim | Optional only (**NC** license) |

### How to read the ML story

We do **not** have real Pakistani bank microdata in the open project. So we train methodology models on international public data, localize with Pakistan-calibrated synthetic data (shaped by public SBP aggregates), and keep a clear **Tier D** path: when a bank provides authorized data, train a bank-scoped model on the same feature schema and activate it — the investigation/STR system does not need to be rebuilt. Details: [docs/ml-pipeline.md](docs/ml-pipeline.md).

---

## Stack (planned)

Python 3.11 · FastAPI · PostgreSQL · Redis · XGBoost/LightGBM · SHAP · LangGraph · React/TS/Vite/Tailwind/shadcn · Docker Compose · OpenTelemetry · LangSmith (optional)

---

## Data tiers (never conflate)

1. **Public research data** (PaySim, …)  
2. **Official Pakistani aggregates** (SBP reviews — calibration only)  
3. **Synthetic Pakistani banking data** (default demo)  
4. **Real bank data** (future authorized — not in v1)

---

## Disclaimer

Synthetic records are labeled synthetic. They do not belong to real Pakistani banks. STR drafts are not filed reports. This software is not an officially approved SBP or FMU system.
