# Operations guide

How to run, demo, and configure FinAgent-AI in a development or evaluation environment.

---

## Stack services

| Service | Default | Notes |
|---------|---------|-------|
| Frontend | http://localhost:8080 (Compose) or :5173 (Vite) | Analyst workbench |
| Backend | http://localhost:8000 | OpenAPI at `/docs` |
| PostgreSQL | host `5433` → container `5432` | Avoids local Postgres conflicts |
| Redis | `6379` | Feature store / rate-limit cache |

```bash
docker compose up --build
```

Optional synthetic data:

```bash
docker compose exec backend python -m scripts.seed_synthetic_demo
```

---

## Demo walkthrough

1. Sign in as `analyst@example.com` / `ChangeMeAnalyst123!`
2. Open **Transactions** and filter by Raast or IBFT
3. Open **Investigations**, start an investigation on a case
4. Review the five case questions (ML, agents, evidence, assessment, checklist)
5. Open **STR Review**, then approve / reject / edit / reinvestigate
6. Confirm `filing_status` remains `not_submitted`
7. As admin, inspect `/api/v1/audit` for decision and ingest events

Product orientation for new users: **/help** (public) or **/guide** (signed in).

---

## Configuration highlights

See `.env.example`.

| Variable | Purpose |
|----------|---------|
| `INVESTIGATION_RISK_THRESHOLD` | Risk score that opens an investigation |
| `ML_DEFAULT_ARTIFACT` | Active model id (default `pk_ops_xgb_v1`) |
| `LLM_PROVIDER` / `THREAT_INTEL_PROVIDER` | `mock` for offline demos |
| `RATE_LIMIT_*` | Auth / ingest / API limits |
| `OTEL_ENABLED` + OTLP endpoint | Optional tracing export |
| `LANGSMITH_TRACING` | Optional LLM tracing (off by default) |
| `PROMPT_INJECTION_HARDENING` | Keep enabled outside local experiments |
| `STR_AUTO_SUBMIT` | Forced false — no FMU auto-filing |

---

## Training the ops model

```bash
cd backend
python -m scripts.train_pk_ops
```

Artifacts land under `ml/artifacts/<id>/` (`model.joblib` is gitignored; metadata/evaluation JSON may be tracked).

---

## Automated checks

```bash
cd backend
pytest -q -m "not e2e"
pytest -q -m e2e          # requires Postgres + trained artifact
python -m scripts.run_e2e
```

---

## Hard product constraints

- STR drafts only — never auto-submit to FMU/goAML
- Model score is a risk signal, not proof of guilt
- Humans authorize STR dispositions (`fraud_analyst` / `admin`)
- No account freezes or fund movement from this application
- Not an officially approved SBP/FMU system

---

## Known limitations

- LangGraph checkpointer is in-memory (process-local); durable checkpointers are a production hardening step
- Live LLM / threat-intel providers default to mock adapters
- Tier D bank ingest is an interface path — real bank microdata is not included
- SSO/IAM integration is out of scope for the current workbench
