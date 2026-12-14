# Proposed Directory Structure (Redesign)

Created starting Phase 2 (except current `docs/` + `ml/` placeholders).

```text
FinAgent-AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/              # auth, dashboard, transactions, investigations,
│   │   │                        # reports (STR), ml, audit, settings
│   │   ├── agents/              # hybrid agents
│   │   ├── workflows/           # LangGraph
│   │   ├── ml/
│   │   ├── data/
│   │   │   ├── pipelines/       # paysim/, momtsim/, banksim/, ieee_cis/
│   │   │   ├── synthetic/       # PK generator
│   │   │   └── cards/
│   │   ├── tools/
│   │   ├── integrations/        # llm/, threat_intelligence/
│   │   ├── models/              # ORM (incl. str_drafts)
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── core/
│   │   ├── database/
│   │   └── main.py
│   ├── tests/
│   ├── migrations/
│   ├── scripts/                 # seed, generate_pk_synthetic, train_*
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                    # STR review page; PK channel filters
├── ml/
│   ├── datasets/                # gitignored bulk
│   ├── artifacts/
│   ├── notebooks/
│   └── README.md
├── docs/
│   ├── feasibility-study.md
│   ├── pakistan-banking-data.md
│   ├── architecture.md
│   ├── ...
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```
