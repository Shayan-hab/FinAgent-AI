# Pakistan Banking Data Architecture

This document is the canonical description of **how FinAgent-AI treats data** for Pakistani banks and DFIs.

It distinguishes four tiers. **Never represent one tier as another.**

| Tier | Name | Role in FinAgent-AI |
|------|------|---------------------|
| **A** | Public research datasets | Stage 1 base/research models (e.g. PaySim); methodology & baselines |
| **B** | Official Pakistani aggregate statistics | Channel definitions + synthetic **calibration targets** only (not txn rows) |
| **C** | Synthetic Pakistani banking graph | Stage 2 default investigation DB, ops model, demos |
| **D** | Real bank data | Stage 3 bank-specific reliability — authorized ingest; **path designed in v1, data not present** |

**Progressive path:** A (international) → B+C (Pakistan-calibrated) → D (specific bank).  
Same feature schema and model registry so switching to a bank-trained artifact does not rewrite the investigation system.

Disclaimer: FinAgent-AI is **not** approved by SBP or FMU. Synthetic records do **not** belong to any real Pakistani bank.

---

## 1. Pakistan payment environment (schema targets)

Default currency: **PKR**. Other currencies via `currency` field (ISO 4217).

### 1.1 Channels & rails (application enums)

| `transaction_channel` | Typical `payment_rail` | Notes |
|----------------------|------------------------|-------|
| `raast_p2p` | `raast` | Instant person-to-person |
| `raast_p2m` | `raast` | Person-to-merchant / QR |
| `ibft` | `1link` | Interbank fund transfer |
| `mobile_banking` | `bank_app` | Bank mobile app |
| `internet_banking` | `bank_web` | Browser banking |
| `branchless_banking` | `bvs_agent` / `wallet` | Agent / branchless |
| `atm` | `1link_atm` | Cash withdrawal / related |
| `pos` | `card_scheme` | Card present |
| `ecommerce` | `card_scheme` / `gateway` | Card-not-present / online |
| `bill_payment` | `1link_bill` / `raast` | Utility & bills |
| `mobile_topup` | `telco` / `bank_app` | Airtime |
| `cash_deposit` | `branch` / `cdm` | Deposit |
| `cash_withdrawal` | `branch` | Teller withdrawal |

`transaction_type` remains a finer business type (transfer, purchase, withdrawal, topup, …) orthogonal to channel where needed.

### 1.2 Geography

Synthetic addresses use Pakistani **province → city → district** catalogs (configurable JSON).  
Examples of fields: `province_code`, `city`, `district` — synthetic only.

### 1.3 Identifiers (synthetic)

| Concept | Approach |
|---------|----------|
| Customer reference | `PK-CUST-{seed}-{n}` |
| Account | IBAN-**like** synthetic (`PK` + check + bank code + account) — **not** real IBANs |
| Device | Opaque `dev_` hash |
| Phone / CNIC-like | Hashed/tokenized; **excluded from ML feature vectors** |
| Bank codes | Fictional participant codes in a demo bank set |

---

## 2. Tier A — Public research datasets

**Rule:** Separate preprocessing packages. Document mapping. Do **not** concatenate into one training frame labeled “Pakistan.”

### 2.1 PaySim (primary research)

| Item | Detail |
|------|--------|
| Source | Kaggle `ealaxi/paysim1` (Lopez-Rojas et al.) |
| License | CC BY-SA 4.0 (attribute; share-alike for dataset derivatives) |
| Original features | `step`, `type`, `amount`, balances, `nameOrig`/`nameDest`, `isFraud`, `isFlaggedFraud` |
| Original fraud definition | Simulated ATO emptying via TRANSFER then CASH_OUT |
| Limitations | Not Pakistan; not Raast/IBFT; mobile-money African calibration; balance features leakage risk |
| Pipeline | `backend/app/data/pipelines/paysim/` |
| Mapping (conceptual) | `TRANSFER`→transfer, `CASH_OUT`→withdrawal-like, `PAYMENT`→P2M-like — **tagged `source=paysim`** |
| Final use | Research artifact `model_paysim_xgb_v*`; comparison metrics only unless explicitly selected |

### 2.2 MoMTSim labeled CSV (typology prior)

| Item | Detail |
|------|--------|
| Source | Mendeley Data DOI `10.17632/zhj366m53p` (CC BY 4.0) |
| Original fraud themes | SIM swap / ATO, refund fraud, PII sharing (per authors) |
| Limitations | SSA mobile money; not SBP statistics |
| Pipeline | `pipelines/momtsim/` (optional download) |
| Use | Scenario design inspiration + optional research metrics |

### 2.3 BankSim (optional, NC)

| Item | Detail |
|------|--------|
| Source | Kaggle `ealaxi/banksim1` |
| License | **CC BY-NC-SA 4.0** — non-commercial |
| Use | Optional research only; document NC in UI model card |
| Pipeline | `pipelines/banksim/` |

### 2.4 IEEE-CIS (optional, weak PK fit)

| Item | Detail |
|------|--------|
| Source | Kaggle IEEE-CIS competition data |
| Domain | CNP e-commerce fraud |
| Use | Optional benchmark; **not** default PK ops model |
| Pipeline | `pipelines/ieee_cis/` |

Each pipeline must emit a **dataset card** JSON:

```json
{
  "dataset_id": "paysim",
  "tier": "A",
  "license": "CC-BY-SA-4.0",
  "original_features": [],
  "fraud_definition": "...",
  "limitations": [],
  "preprocessing_steps": [],
  "feature_mapping": {},
  "output_schema_version": "internal_features_v1"
}
```

---

## 3. Tier B — Official aggregates (SBP and related)

Use SBP **Payment Systems Reviews** / quarterly reviews and public digital-payment strategy materials to:

- Confirm channel vocabulary (Raast P2P/P2M, 1LINK IBFT, ATM, POS, mobile, etc.)
- Set **rough** synthetic mix knobs (e.g. higher mobile/Raast share in recent years)

**Forbidden:** treating published millions/trillions PKR aggregates as individual training rows.

Calibration is documented in generator config comments + `docs/` (e.g. “target volume share mobile-like ≈ X% — illustrative, not official microdata”).

FMU / AML Act / goAML circulars inform **STR draft structure and analyst workflow**, not ML labels.

---

## 4. Tier C — Pakistan synthetic generator

Module (planned): `backend/app/data/synthetic/` (+ CLI `scripts/generate_pk_synthetic.py`)

### 4.1 Entities generated (interconnected)

Customers → Accounts → Devices → Sessions → Auth events → Beneficiaries → Merchants → Transactions → Labels → optional Investigation seeds → Evidence stubs

All rows: `is_synthetic = true`, `data_tier = "C"`, `generator_version`, `seed`.

### 4.2 Fraud scenarios (required)

| ID | Scenario | Typical signals |
|----|----------|-----------------|
| S1 | SIM swap / account takeover | New device, OTP failures, IP change, sudden transfers |
| S2 | Phishing-related unauthorized activity | New beneficiary, atypical channel, odd hour |
| S3 | Mule account flows | High inbound then rapid outbound; many counterparties |
| S4 | Rapid successive transfers | High velocity window (e.g. N txns / 15–60 min) |
| S5 | Unusual ATM withdrawals | ATM amount/frequency deviation vs history |
| S6 | Suspicious account networks | Shared device / beneficiary graph density |
| S7 | New-device account access | First-seen device + material payment |
| S8 | Suspicious branchless banking | Agent/location anomaly + amount spike |

Also generate **legitimate** majority traffic and **ambiguous** cases (insufficient evidence).

### 4.3 Reproducibility

- `SYNTHETIC_SEED` (int)  
- Deterministic Faker/RNG streams per entity type  
- Scenario pack YAML: counts, amount bands (PKR), channel mixes  

### 4.4 Quality checks

- Referential integrity (txn → account → customer)  
- Timestamps monotonic per account where required  
- No future leakage in feature snapshots  
- Label consistency with injected scenario rules  
- Currency default PKR  
- `is_synthetic` always true  

---

## 5. Feature engineering (Pakistan ops schema)

Leakage rule: only information with `event_time < transaction.timestamp`.

| Feature | Notes |
|---------|-------|
| `transaction_amount_pkr` | Amount in PKR (FX convert if needed using rate at t−) |
| `transaction_channel` | Enum above |
| `payment_rail` | Enum above |
| `transaction_type` | Business type |
| `customer_average_transaction_amount` | Historical mean PKR |
| `customer_transaction_velocity` | Count in rolling windows |
| `beneficiary_first_seen` | Bool / age days |
| `device_first_seen` | Bool / age days |
| `ip_first_seen` | Bool / age days |
| `failed_login_count` | Windowed |
| `otp_failure_count` | Windowed |
| `new_device_indicator` | Derived |
| `unusual_transaction_hour` | Vs customer hour histogram |
| `unusual_location_indicator` | Vs historical cities/provinces |
| `account_transfer_frequency` | Windowed |
| `beneficiary_count_24h` | Distinct beneficiaries |
| `sender_receiver_relationship` | Categorical: self/known/new/mule_suspect_rule |
| `transaction_amount_deviation` | Z-score / ratio vs history |
| `previous_suspicious_activity` | Prior **case** flags available before t (not future labels) |
| `account_age_days` | |

**Excluded from ML features:** raw CNIC, raw phone, plaintext secrets.

---

## 6. Model training vs evaluation sets

| Artifact | Data | Label |
|----------|------|-------|
| `paysim_xgb_v1` | Tier A PaySim processed | PaySim `isFraud` (Stage 1 base/research) |
| `pk_ops_xgb_v1` | Tier C train split (time or stratified by scenario) | Scenario/rule labels (Stage 2 default) |
| `pk_ops_eval_v1` | Tier C holdout + ambiguous scenarios | Same |
| `bank_<id>_xgb_v*` | Tier D authorized bank extract | Bank fraud/case labels (Stage 3) |
| Optional others | BankSim / MoMTSim / IEEE | Own labels; separate cards |

UI **Model Performance** page must show **dataset_id / tier / bank_id** next to every metric.

### Tier D onboarding (when a bank provides data)

1. Legal/authorized access only; never invent “real” bank rows.  
2. Map bank fields → `internal_features_v1` (channels, PKR amounts, device/IP hashes, etc.).  
3. Train/evaluate bank-scoped artifact; register in model registry.  
4. Activate via `ML_DEFAULT_ARTIFACT` or future per-tenant setting.  
5. Recalibrate investigation thresholds and correlation rules for that bank.  
6. Investigation agents + STR HITL remain unchanged — only scoring/rules specialize.

This is how the platform becomes **reliable for a specific bank** without rebuilding the product.

---

## 7. Investigation & STR data products

- Internal **investigation report** (evidence-linked JSON)  
- **STR preparation draft** (Pakistan FMU-oriented sections; configurable template)  
- Status: `DRAFT` → analyst approve/reject/edit/reinvestigate  
- **No automatic FMU submission**

---

## 8. Known limitations

1. No Tier D data in the open project.  
2. Tier C realism is bounded by published aggregates + expert rules — not microdata.  
3. Tier A geographies/products ≠ Pakistan rails.  
4. BankSim NC license restricts commercial reuse.  
5. Calibration can be wrong in the tail (fraud is rare and adversarial).  
6. STR draft ≠ filed STR.

---

## 9. Data quality & provenance checklist

- [ ] Every DB row used in demos has `is_synthetic` / tier metadata where applicable  
- [ ] Every model artifact has a dataset card  
- [ ] SBP numbers cited only as aggregate references with links/dates  
- [ ] Frontend never labels synthetic KPIs as “national fraud rates”  
- [ ] Download scripts refuse to commit bulk CSVs to git  
