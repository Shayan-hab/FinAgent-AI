# API Design (`/api/v1`) — Pakistan Redesign

Auth: JWT Bearer. RBAC on backend.  
Amounts: decimal-safe. Default currency PKR.

---

## System / Auth / Dashboard

Unchanged in spirit from prior design:

- `GET /health`, `GET /ready`, `GET /api/v1/system/status`  
- `POST /api/v1/auth/login|refresh`, `GET /api/v1/auth/me`  
- Dashboard aggregates from DB only (no hardcoded KPIs)  

Dashboard copy uses investigation / STR language (not SAR).

---

## Transactions

| Method | Path | Notes |
|--------|------|-------|
| GET | `/api/v1/transactions` | Filters: channel, rail, risk, date, amount PKR, customer |
| GET | `/api/v1/transactions/{id}` | Includes ML + linked investigation |
| POST | `/api/v1/transactions` | Ingest PK-shaped payload → score → maybe investigate |
| POST | `/api/v1/transactions/batch` | Batch ingest |

### Ingest body (illustrative)

```json
{
  "transaction_reference": "TXN-PK-1001",
  "customer_id": "...",
  "account_id": "...",
  "amount": "185000.00",
  "currency": "PKR",
  "transaction_channel": "raast_p2p",
  "payment_rail": "raast",
  "transaction_type": "transfer",
  "beneficiary_account_ref": "PK00DEMO000123456789",
  "source_ip": "203.0.113.10",
  "device_fingerprint": "dev_...",
  "province": "Sindh",
  "city": "Karachi",
  "timestamp": "2026-03-12T21:15:00+05:00"
}
```

Response includes prediction, SHAP top features, and `investigation_id` when triggered.

---

## Machine Learning

| Method | Path | Notes |
|--------|------|-------|
| POST | `/api/v1/ml/predict` | Default: **ops** Tier C model |
| POST | `/api/v1/ml/batch-predict` | |
| GET | `/api/v1/ml/model-info` | Includes `dataset_id`, `data_tier`, `currency` |
| GET | `/api/v1/ml/evaluation` | Metrics **tagged by dataset** |
| GET | `/api/v1/ml/models` | List ops + research artifacts |

503 if no model and `ALLOW_DEV_ML_FALLBACK=false`.

---

## Investigations

Same resource shape as prior design (`start`, `retry`, `timeline`, `evidence`, `agents`, optional SSE), with payloads exposing:

- channel / rail  
- five-question summary block (ml / agents / evidence / assessment / analyst_checklist)  

---

## Reports → STR drafts

| Method | Path | Roles | Description |
|--------|------|-------|-------------|
| GET | `/api/v1/reports` | analyst+ | List internal + STR drafts |
| GET | `/api/v1/reports/{id}` | analyst+ | |
| POST | `/api/v1/reports/{id}/approve` | fraud_analyst, admin | Approve draft (still not filed) |
| POST | `/api/v1/reports/{id}/reject` | fraud_analyst, admin | |
| POST | `/api/v1/reports/{id}/edit` | fraud_analyst, admin | New version |
| POST | `/api/v1/reports/{id}/request-reinvestigation` | analyst+ | Resume graph |
| POST | `/api/v1/reports/{id}/escalate` | fraud_analyst, admin | |
| POST | `/api/v1/reports/{id}/inconclusive` | fraud_analyst, admin | |

No endpoint submits to FMU. `filing_status` remains `not_submitted`.

Optional later: `GET /api/v1/reports/{id}/export/str-template` — offline template export only.

---

## Audit / Settings / Users

Unchanged intent. Settings include Pakistan thresholds, channel investigation overrides, LLM/TI providers. Secrets never returned.
