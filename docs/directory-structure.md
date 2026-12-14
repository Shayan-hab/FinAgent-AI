# Repository structure

```text
FinAgent-AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/           # auth, dashboard, transactions, investigations,
│   │   │                    # reports (STR), ml, features, audit, settings
│   │   ├── agents/           # hybrid investigation agents
│   │   ├── workflows/        # LangGraph orchestration
│   │   ├── ml/               # train / predict / explain
│   │   ├── data/             # synthetic generator + research pipelines
│   │   ├── tools/            # allowlisted read-only agent tools
│   │   ├── integrations/     # LLM + threat intelligence adapters
│   │   ├── models/           # SQLAlchemy ORM
│   │   ├── schemas/          # Pydantic API schemas
│   │   ├── services/         # business logic
│   │   ├── observability/    # OTel + LangSmith hooks
│   │   ├── core/             # config, auth, masking, rate limits
│   │   └── database/         # Postgres + Redis clients
│   ├── tests/
│   ├── migrations/
│   ├── scripts/              # seed, train, e2e runner
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                 # React analyst workbench
├── ml/
│   ├── artifacts/            # model binaries gitignored; metadata tracked
│   ├── datasets/             # bulk data gitignored
│   └── notebooks/
├── docs/
├── docker-compose.yml
├── LICENSE
└── README.md
```
