# Database Design (Pakistan)

PostgreSQL is authoritative. Redis is cache/feature store only.  
Amounts: `NUMERIC(18, 4)` — never float. Default currency **PKR**.

All demo financial entities carry `is_synthetic BOOLEAN NOT NULL DEFAULT TRUE` (or equivalent provenance).

---

## ER overview

```text
users
customers ──< accounts ──< transactions ──< fraud_predictions
   │              │              │
   │              │              └── beneficiaries (counterparty refs)
   ├── devices / device_fingerprints
   ├── authentication_logs
   ├── merchants (ref)
   └── investigations ──< agent_execution_logs
                    ├── evidence_records
                    ├── investigation_reports (internal)
                    ├── str_drafts (versioned)     ← replaces sar_reports as primary
                    └── analyst_decisions
audit_logs
geography_ref (optional seed table: province/city/district)
```

---

## Key Pakistan fields on `transactions`

| Column | Type | Notes |
|--------|------|-------|
| amount | NUMERIC(18,4) | |
| currency | CHAR(3) | default `PKR` |
| amount_pkr | NUMERIC(18,4) | normalized for analytics |
| transaction_channel | VARCHAR | `raast_p2p`, `raast_p2m`, `ibft`, … |
| payment_rail | VARCHAR | `raast`, `1link`, `bank_app`, … |
| transaction_type | VARCHAR | transfer/purchase/withdrawal/… |
| beneficiary_account_ref | VARCHAR NULL | synthetic |
| beneficiary_bank_code | VARCHAR NULL | fictional participant code |
| merchant_id | UUID NULL | |
| source_ip | VARCHAR | |
| device_fingerprint | VARCHAR | |
| province | VARCHAR NULL | |
| city | VARCHAR NULL | |
| district | VARCHAR NULL | |
| channel_metadata | JSONB | e.g. Raast alias type, agent ID (synthetic) |
| is_synthetic | BOOLEAN | |
| timestamp | TIMESTAMPTZ | |

Indexes: `(customer_id, timestamp DESC)`, `(transaction_channel)`, `(beneficiary_account_ref)`, `(transaction_reference)`.

---

## Core tables (summary)

Unchanged intent from prior design for: `users`, `customers`, `accounts`, `device_fingerprints`, `authentication_logs`, `fraud_predictions`, `investigations`, `agent_execution_logs`, `evidence_records`, `analyst_decisions`, `audit_logs`.

### Additions / changes

**customers**

- `province`, `city`, `district` (synthetic)  
- `is_synthetic`  
- `customer_segment` (optional: retail/SME)  
- No CNIC/phone as ML features; if stored for realism, store **hashed** only and exclude from scoring views  

**authentication_logs**

- `event_type` includes `otp_request`, `otp_failure`, `otp_success`, `login_success`, `login_failure`  
- Supports SIM-swap / phishing scenarios  

**beneficiaries** (new)

| Column | Notes |
|--------|-------|
| id | UUID |
| customer_id | owner |
| beneficiary_account_ref | synthetic |
| beneficiary_bank_code | |
| display_name | |
| first_seen_at / last_seen_at | |
| is_synthetic | |

**merchants** (new, lightweight)

- synthetic merchant refs for POS/ecommerce/Raast P2M  

### Reports: STR drafts (primary)

**`str_drafts`** (replaces `sar_reports` as primary regulatory concept)

| Column | Notes |
|--------|-------|
| id | UUID |
| investigation_id | FK |
| report_version | INT |
| report_content | JSONB structured STR preparation |
| report_markdown | TEXT |
| template_id | e.g. `pk_fmu_str_prep_v1` |
| report_status | draft/approved/rejected/superseded |
| generated_at / approved_at / approved_by | |
| filing_status | always `not_submitted` in app automation |

**`investigation_reports`**

- Internal evidence-linked narrative (JSON) separate from STR template  

Legacy name `sar_reports` will **not** be used in schema.

---

## Investigation status values (proposed)

`pending` → `running` → `awaiting_review` → `reinvestigation` → `completed` | `rejected` | `escalated` | `inconclusive`

---

## Redis keys (versioned)

Implemented in `backend/app/services/feature_store/`:

| Key | TTL | Purpose |
|-----|-----|---------|
| `customer:{id}:features:v1` | 15m | Scoring feature snapshot |
| `customer:{id}:recent_transactions:v1` | 5m | Recent activity |
| `customer:{id}:known_devices:v1` | 30m | Device history |
| `customer:{id}:beneficiaries:v1` | 30m | Known beneficiaries |
| `customer:{id}:channel_stats:v1` | 15m | Channel mix stats |
| `ip:{ip}:reputation:v1` | 1h | Threat intel cache |
| `transaction:{id}:prediction:v1` | 24h | Prediction cache |

Rules: schema version in key; miss → Postgres; invalidate customer keys after ingest; Postgres remains source of truth.

---

## Alembic

1. Initial migration: full PK-aware schema  
2. Seed: demo bank users, geography catalog, synthetic generator load  
3. LangGraph checkpoint tables as required by library version  
