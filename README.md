# FinAgent-AI

**Pakistan-calibrated multi-agent fraud investigation platform**

FinAgent-AI helps bank fraud teams investigate suspicious digital payments across Raast, IBFT/1LINK, branchless banking, ATM, POS, and related channels. It combines ML risk scoring, specialist investigation agents, evidence correlation, and human-approved **STR preparation drafts** (FMU/goAML-informed).

> **Disclaimer:** Not an SBP- or FMU-approved product. STR outputs are preparation drafts only and are never auto-submitted to FMU. Synthetic demo data is labeled and does not belong to any real Pakistani bank.

---

## Why it exists

A model score alone is not enough for an analyst to act. FinAgent-AI turns a high-risk payment into an evidence-backed case that answers:

1. Why did the model flag this payment?
2. What did each investigation agent discover?
3. Which evidence supports or contradicts suspicion?
4. Why did the system reach this assessment?
5. What should the analyst review before deciding?

---

## Product capabilities

| Area | What you get |
|------|----------------|
| **Transaction monitoring** | PKR ingest, Pakistan channel/rail vocabulary, risk categories |
| **ML scoring** | Tier C ops model (XGBoost) with SHAP-style top features |
| **Investigation agents** | Customer, IP/TI, device, transaction/auth (SQL/Python first) |
| **Correlation** | Configurable rules engine + optional LLM narrative assist |
| **Orchestration** | LangGraph workflow with checkpoints and human-in-the-loop |
| **STR Review** | Versioned drafts: approve, reject, edit, escalate, reinvestigate |
| **Workbench UI** | Analyst dashboard, channel filters, case view, Help guide |
| **Security** | JWT/RBAC, rate limits, PII masking, prompt-injection hardening |

---

## Quick start

### Full stack (Docker)

```bash
cp .env.example .env
docker compose up --build
```

| Service | URL |
|---------|-----|
| Analyst UI | http://localhost:8080 |
| API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

**Demo accounts** (seeded on startup):

| Role | Email | Password |
|------|-------|----------|
| Fraud analyst | `analyst@example.com` | `ChangeMeAnalyst123!` |
| Admin | `admin@example.com` | `ChangeMeAdmin123!` |

### Local development

```bash
# Infrastructure
docker compose up -d postgres redis

# Backend
cd backend
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed_users
python -m scripts.train_pk_ops   # if model artifact missing
uvicorn app.main:app --reload --port 8000

# Frontend
cd ../frontend
npm install
npm run dev   # http://127.0.0.1:5173
```

---

## Repository layout

```text
FinAgent-AI/
├── backend/          # FastAPI API, agents, ML, migrations, tests
├── frontend/         # React analyst workbench
├── docs/             # Architecture, data, security, operations
├── ml/               # Artifacts & datasets (binaries gitignored)
├── docker-compose.yml
└── README.md
```

---

## Documentation

| Document | Purpose |
|----------|---------|
| [docs/operations.md](docs/operations.md) | Runbook, demos, configuration |
| [docs/architecture.md](docs/architecture.md) | System design |
| [docs/agent-workflow.md](docs/agent-workflow.md) | Agents, rules, LangGraph, STR |
| [docs/pakistan-banking-data.md](docs/pakistan-banking-data.md) | Data tiers A–D |
| [docs/ml-pipeline.md](docs/ml-pipeline.md) | Ops vs research models |
| [docs/api-design.md](docs/api-design.md) | REST contracts |
| [docs/database-design.md](docs/database-design.md) | Schema |
| [docs/security.md](docs/security.md) | AuthZ, masking, limits |
| [docs/feasibility-study.md](docs/feasibility-study.md) | Scope decisions |
| [docs/roadmap.md](docs/roadmap.md) | Future enhancements |

---

## Testing

```bash
cd backend
pytest -q -m "not e2e"     # unit / component
pytest -q -m e2e           # full pipeline (Postgres + trained model required)
```

```bash
cd frontend
npm run build
```

---

## Data tiers (do not conflate)

1. **Public research data** (e.g. PaySim) — methodology only  
2. **Official Pakistani aggregates** (SBP) — calibration knobs, not microdata  
3. **Synthetic Pakistani banking graph** — default demo and ops model  
4. **Real bank data** — authorized Tier D path; interface ready, not included in v1  

---

## Stack

Python 3.11 · FastAPI · PostgreSQL · Redis · XGBoost · SHAP · LangGraph · React · TypeScript · Vite · Tailwind · Docker Compose · OpenTelemetry (optional)

---

## License

MIT — see [LICENSE](LICENSE).
