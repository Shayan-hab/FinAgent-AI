# System Architecture (Pakistan Redesign)

## Project

**FinAgent-AI** — Pakistan-calibrated, evidence-driven multi-agent fraud **investigation** platform for banks and DFIs operating in Pakistan.

Not a generic US/EU detector with `currency=PKR`. Schema, channels, scenarios, agents, and reporting are designed around Pakistan’s digital payment and AML/CFT workflow (Raast, 1LINK/IBFT, branchless banking, STR/goAML-oriented drafts).

## Inspection Result

| Item | Status |
|------|--------|
| Repository | Greenfield (docs only from Phase 1) |
| Application code | Not started |
| This revision | Feasibility-driven Phase 1 redesign |

See also: [feasibility-study.md](feasibility-study.md), [pakistan-banking-data.md](pakistan-banking-data.md).

---

## Product north star — five questions per case

Every investigation UI must make these answerable:

1. Why did the ML model flag this transaction?  
2. What did each investigation agent discover?  
3. What evidence supports or contradicts suspicion?  
4. Why did the system reach its investigation assessment?  
5. What should the human analyst review before deciding?

---

## Architectural style

**Modular monolith** (FastAPI + internal modules), React SPA, PostgreSQL (system of record), Redis (cache/features only).

Rationale: consistent investigation state, simpler local demos, strong auditability. Module boundaries allow later service splits.

---

## Component diagram

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ React frontend (analyst workbench)                                      │
│ Login · Dashboard · Txns · Investigations · STR Review · Model · Audit  │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ /api/v1
┌────────────────────────────────▼────────────────────────────────────────┐
│ FastAPI modular monolith                                                │
│  API → Services → Repositories                                          │
│                                                                         │
│  ┌─ Data engineering ───────────────────────────────────────────────┐   │
│  │ pipelines: paysim | momtsim? | banksim? | ieee_cis?              │   │
│  │ synthetic/: Pakistan graph generator (Tier C)                    │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  ┌─ ML ──────────────────┐   ┌─ LangGraph workflow ─────────────────┐  │
│  │ XGBoost (+LightGBM)   │   │ Coordinator (graph + conditional LLM)│  │
│  │ SHAP explanations     │   │ Customer/IP/Device/Txn = code+SQL    │  │
│  │ Ops model = Tier C    │   │ Correlation = rules + LLM assist     │  │
│  │ Research models = A   │   │ STR draft = LLM + Pydantic           │  │
│  └───────────────────────┘   └──────────────────────────────────────┘  │
│  Integrations: LLM adapters · Threat intel adapters (real|mock)         │
└───────────────┬──────────────────────────────┬──────────────────────────┘
                │                              │
         PostgreSQL                     Redis (features/cache)
                │
         OTel · LangSmith · structured logs
```

---

## End-to-end workflow

```text
Transaction ingest (PK channels, PKR default)
        → validate + load features (Postgres/Redis)
        → ML predict + SHAP (ops model)
        → risk_score 0–100 + category
        → if threshold: create Investigation
        → LangGraph (background):
              parallel: Customer | IP | Device | Transaction/Auth
              → evidence validation
              → correlation (rules + LLM assist)
              → more investigation? (bounded)
              → internal report + STR preparation DRAFT
        → human interrupt (approve / reject / edit / reinvestigate / escalate / inconclusive)
        → audit + END
```

**Never:** auto-file STR to FMU; auto-freeze accounts; treat ML score as guilt.

---

## Hybrid agent policy (locked)

| Agent | Approach |
|-------|----------|
| Investigation Coordinator | LangGraph + conditional LLM reasoning |
| Customer Behavior | Python + SQL + statistics (PKR) |
| IP Intelligence | Threat intel APIs + Python |
| Device Investigation | Python + SQL |
| Transaction Analysis | SQL + Python (Raast/IBFT/ATM/POS/…) |
| Fraud Correlation | Evidence rules + LLM reasoning assist |
| Report / STR Generation | LLM + Pydantic structured outputs |

Most agents are deterministic and unit-testable. LLMs are reserved for coordination nuance, conflict narration, and grounded report drafting.

---

## Data tiers (summary)

| Tier | Content |
|------|---------|
| A | Public research CSVs — separate pipelines |
| B | SBP aggregates — calibration knobs only |
| C | PK synthetic graph — default E2E + ops ML |
| D | Real bank data — interface stub only in v1 |

Details: [pakistan-banking-data.md](pakistan-banking-data.md).

---

## Reporting (Pakistan)

- Primary concept: **Suspicious Transaction Report (STR)** preparation draft (FMU/goAML-informed).  
- Secondary: structured internal investigation report.  
- US **SAR** is not the default filing metaphor.  
- Status remains DRAFT until a human with `fraud_analyst`/`admin` role acts.  
- No automatic regulator submission.

---

## Configuration highlights

- `INVESTIGATION_RISK_THRESHOLD`  
- `LLM_PROVIDER=mock|openai|…`  
- `THREAT_INTEL_PROVIDER=mock|abuseipdb|…`  
- `SYNTHETIC_SEED`  
- `DEFAULT_CURRENCY=PKR`  
- Model artifact selection: ops vs research  

---

## Non-goals (v1)

See [feasibility-study.md](feasibility-study.md) §7. Includes: official SBP/FMU approval claims, blind dataset merges, equal-LLM agent swarm, live goAML filing.
