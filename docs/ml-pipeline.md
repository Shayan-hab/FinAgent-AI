# ML Pipeline (Pakistan Redesign)

## Principles

1. **Separate pipelines** per public dataset — no blind merges.  
2. **Progressive maturity:** international research → Pakistan-calibrated synthetic → bank-specific authorized data.  
3. **Default scoring in open v1** uses Tier C Pakistan synthetic ops features (until a bank provides Tier D).  
4. Research models (PaySim, etc.) are clearly labeled for comparison.  
5. SHAP explanations answer “why did the model flag this?”  
6. No CNIC / raw phone features. Leakage-safe time cuts.  
7. Same feature schema + model registry so a bank can **swap in** its own trained artifact without rewriting the investigation platform.

---

## Progressive model maturity (product intent)

This matches the intended real-world path when labeled Pakistani microdata is scarce:

```text
Stage 1 — International / public research (Tier A)
  Train a base fraud detector (e.g. PaySim) to validate ML methodology,
  imbalance handling, SHAP, and evaluation discipline.

Stage 2 — Pakistan general calibration (Tier B + Tier C)
  Use SBP (and similar) *aggregate* statistics only to shape channel mix
  and amount bands in the synthetic generator — NOT as row-level labels.
  Train / adapt an ops model on Tier C synthetic PK transactions so the
  live API speaks Raast/IBFT/branchless features.

Stage 3 — Bank-specific reliability (Tier D)
  When a bank authorizes labeled (or weakly labeled) transaction history,
  map it into the same internal feature schema and:
    - retrain or continue-train a bank-scoped XGBoost/LightGBM artifact
    - recalibrate decision thresholds / investigation trigger
    - optionally tune correlation rules
  Register as e.g. `bank_<id>_xgb_v1` and select it via config — agents,
  STR workflow, and APIs stay the same.
```

### Important clarification

| What people often say | What FinAgent-AI actually does |
|----------------------|--------------------------------|
| “Fine-tune on Pakistan general data” | SBP reviews are **aggregates**. They calibrate the **synthetic generator** and channel priors. They are **not** transaction rows for gradient fine-tuning. |
| “Fine-tune” for XGBoost | Prefer **retrain / adapt on a shared feature schema** + threshold calibration. (Neural-style LoRA fine-tuning is not the primary path.) |
| “International model is production PK fraud truth” | No — Tier A is methodology + priors. Production-shaped scoring uses Tier C until Tier D exists. |

**Your understanding is directionally correct:** start from international data because we lack bank microdata; use Pakistan-available general information to make the system more local; design the platform so bank-owned data can make it **reliable for that bank**. The precise mechanism is staged artifacts + registry, not mixing SBP totals into the training matrix.

---

## Module layout

```text
backend/app/ml/           # train, evaluate, predict, shap, registry
backend/app/data/
  pipelines/
    paysim/               # Tier A primary research
    momtsim/              # optional
    banksim/              # optional NC
    ieee_cis/             # optional weak PK fit
    bank_ingest/          # Tier D mapper (interface in v1; full when data exists)
  synthetic/              # Tier C PK generator
  cards/                  # dataset card JSON emitters
ml/artifacts/             # joblib + evaluation JSON (gitignored binaries)
ml/datasets/              # downloads gitignored
```

---

## Training plan (v1)

| Priority | Artifact | Data | Purpose |
|----------|----------|------|---------|
| P0 | `pk_ops_xgb_v1` | Tier C synthetic | Default API `/ml/predict` until Tier D |
| P1 | `paysim_xgb_v1` | PaySim processed | Stage 1 research / base methodology |
| P2 | MoMTSim / BankSim / IEEE | Optional | Non-blocking |
| P3 (ready path) | `bank_<id>_xgb_v*` | Tier D authorized | Bank-specific production artifact |

LightGBM supported as alternate trainer behind config `ML_PRIMARY_MODEL`.  
Active artifact selected by `ML_DEFAULT_ARTIFACT` (or per-tenant config later).

---

## Bank-specific adaptation path (Tier D)

Designed so onboarding a bank does **not** require rewriting agents or STR flow:

1. **Contract:** bank exports (or secure API) map into `internal_features_v1` + labels / case outcomes.  
2. **Pipeline:** `data/pipelines/bank_ingest/` validates schema, leakage rules, PII policy.  
3. **Train:** `scripts/train_bank_model.py --bank-id ...` → artifact in `ml/artifacts/`.  
4. **Register:** model card with `data_tier=D`, `bank_id`, metrics, training window.  
5. **Activate:** set `ML_DEFAULT_ARTIFACT=bank_<id>_xgb_v1` (or tenant setting).  
6. **Recalibrate:** investigation threshold and correlation rule weights per bank.  
7. **Keep HITL:** STR drafts still require human approval; no auto-filing.

v1 ships the **interface, registry, and config switch**; real Tier D training runs only when authorized data is present.

---

## Evaluation

Per artifact:

- Precision, Recall, F1, ROC-AUC, PR-AUC  
- Confusion matrix, FPR, FNR  
- Feature importance + example SHAP  
- `dataset_id`, `data_tier`, `bank_id?`, `generator_version` or research source  

Frontend must display tier labels. Accuracy alone is insufficient.

---

## Risk score

`risk_score = clamp(round(fraud_probability * 100), 0, 100)`  
Thresholds configurable; investigation trigger default ≥ 70 (bank-overridable).

---

## Mapping research → ops (documentation only)

PaySim `TRANSFER`/`CASH_OUT` inform velocity and ATO-like rules in Tier C scenarios — they do **not** become Raast labels without an explicit mapping table in the dataset card.
