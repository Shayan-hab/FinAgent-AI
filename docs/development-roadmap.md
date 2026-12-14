# Development Roadmap (Redesigned Phase 1)

## Phase 1 — Feasibility + Pakistan architecture (**this freeze**)

**Deliverables**

- [x] Feasibility study with constraints — [feasibility-study.md](feasibility-study.md)  
- [x] Pakistan data architecture — [pakistan-banking-data.md](pakistan-banking-data.md)  
- [x] Redesigned architecture, DB, agents (hybrid), API, ML, security docs  
- [x] STR (not SAR) as primary regulatory draft concept  
- [ ] User approval to proceed to Phase 2  

**No application scaffolding until approval.**

---

## Phase 2 — Backend foundation (Pakistan schema)

**Status: implemented (local verify: unit tests + app import; Docker migrate when daemon available)**

- [x] FastAPI + settings (`backend/app`)  
- [x] SQLAlchemy models (channels, rails, STR drafts, synthetic flags)  
- [x] Alembic migration `0001_initial`  
- [x] JWT + RBAC + seed users script  
- [x] Health/ready + API v1 routers (honest Phase 3+/6+/7 stubs)  
- [x] Compose: postgres + redis + backend  

**Verify commands:** see README Phase 2 section.

---

## Phase 3 — Data engineering + ML

**Status: implemented and verified**

**3a Data**  
- [x] Tier C synthetic generator (seeded, scenarios S1–S8)  
- [x] PaySim download + preprocess + dataset card (train when CSV present)  
- [x] Optional dataset stubs documented; bank_ingest interface ready  

**3b ML**  
- [x] Train `pk_ops_xgb_v1` on Tier C (default API model)  
- [x] SHAP top features + evaluation.json tagged `data_tier=C`  
- [x] `/api/v1/ml/predict` returns real model scores  
- [x] Transaction ingest scores + opens investigation when threshold met  

**Note:** Near-perfect metrics on Tier C are expected because scenario features are intentionally separable for demos — not real-bank performance.

---

## Phase 4 — Redis feature store

**Status: implemented**

- [x] Versioned keys (`:v1`) + TTL policies  
- [x] FeatureStore with Postgres fallback builders  
- [x] Ingest path uses Redis/Postgres overlay for scoring  
- [x] Prediction cache + customer cache invalidation after ingest  
- [x] `/api/v1/features/*` inspect/invalidate endpoints  
- [x] fakeredis unit tests

---

## Phase 5 — Hybrid agents (unit)

- Implement code/SQL agents first with tests  
- TI mock + real adapters  
- Correlation rules engine  
- LLM mock for coordinator/STR  

---

## Phase 6 — LangGraph orchestration

Parallel data agents, checkpoints, HITL interrupt, background runner, demo scenarios.

---

## Phase 7 — STR drafts + HITL

Structured STR preparation + internal report; versioning; approve/reject/edit/reinvestigate; audit.  
**No FMU submit.**

---

## Phase 8 — Frontend

Analyst workbench answering the **five questions**; Pakistan channel filters; STR review page (not SAR).

---

## Phase 9 — Observability & security

OTel, LangSmith optional, masking, rate limits, prompt-injection hardening.

---

## Phase 10 — Tests + Docker + handover

E2E: login → Raast/IBFT txn → ML → agents → evidence → STR draft → analyst decision → audit.

**Delivered:** `tests/test_e2e_investigation_flow.py`, full `docker compose` (postgres/redis/backend/frontend), [handover.md](handover.md).

---

## Sequencing constraint

Do **not** block the platform on completing all four research dataset pipelines.  
**P0:** Tier C + hybrid graph + STR HITL. **P1:** PaySim research model. **P2:** other datasets.

---

## GitHub sync policy

Remote: https://github.com/Shayan-hab/FinAgent-AI  

After each completed phase, commit and push to `main` so the GitHub repo stays current with local work.

## Approval gate

Reply **`Proceed with Phase 4`** (or the next phase) when ready.
