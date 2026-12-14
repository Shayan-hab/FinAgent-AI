# Feasibility Study & Constraints

**Project:** FinAgent-AI — Pakistan-calibrated fraud investigation platform  
**Phase:** Redesigned Phase 1  
**Purpose:** Decide what we *will* build, what we *will not*, and why — before writing application code.

---

## 1. Verdict (executive)

| Goal | Feasible for v1? | Decision |
|------|------------------|----------|
| Pakistan banking channels (Raast, IBFT, 1LINK, ATM, POS, branchless, etc.) in schema + UX | **Yes** | Build as first-class enums/fields |
| PKR-default synthetic interconnected banking graph | **Yes** | Primary demonstration & ops scoring dataset |
| Train XGBoost on real Pakistani bank transactions | **No** | No authorized bank data; do not invent “real” PK bank records |
| Use SBP Payment Systems Reviews for channel defs + aggregate calibration | **Yes (aggregates only)** | Never as transaction-level training labels |
| STR / goAML-informed draft workflow (FMU-oriented) | **Yes (draft + HITL only)** | Never auto-submit to FMU; not “SBP/FMU approved” |
| Hybrid agents (most deterministic, few LLM) | **Yes — preferred** | More testable/explainable than 7 equal LLMs |
| Blind-merge PaySim + IEEE-CIS + BankSim + MoMTSim into one training table | **No** | Separate pipelines; no fake unified “PK ground truth” |
| Full IEEE-CIS as primary PK model | **Poor fit** | Optional research benchmark only |
| PaySim / MoMTSim as research feature/typoology priors | **Yes (with limits)** | Document origin; map → internal schema carefully |
| BankSim as research source | **Conditional** | CC BY-**NC**-SA — OK for non-commercial portfolio; flag NC constraint |
| Production goAML XML live filing | **Out of scope v1** | Template-informed STR draft JSON/Markdown only |
| AbuseIPDB/VirusTotal live TI | **Optional** | Adapter + labeled mock mandatory |

**Overall:** Build a **reliable Pakistan-calibrated investigation platform** powered by (1) a reproducible PK synthetic graph for E2E demos and ops features, (2) separately processed public research datasets for ML methodology, and (3) hybrid agents that answer the five analyst questions. Do **not** overclaim data authenticity or regulatory approval.

**Progressive ML intent (aligned with product roadmap):**

1. Use **international/public** datasets (Tier A) when Pakistani microdata is unavailable — base methodology model.  
2. Use **Pakistan-available general information** (Tier B aggregates + Tier C synthetic shaped by those aggregates) to localize features/channels — **not** by treating SBP totals as training rows.  
3. When a **specific bank** authorizes data (Tier D), retrain/adapt on the same feature schema and swap the model artifact so the system becomes reliable for that bank — agents/STR workflow stay.

---

## 2. Dataset feasibility

### 2.1 PaySim (`ealaxi/paysim1`)

| Aspect | Assessment |
|--------|------------|
| Access | Kaggle download (account required); ~6.3M rows / ~500MB |
| License | Commonly cited **CC BY-SA 4.0** — attribute + share-alike for derivatives of the dataset |
| Domain | Synthetic **mobile money** (African service calibration) — useful analogy for **branchless / wallet-like** flows, **not** Raast/IBFT |
| Fraud definition | Simulated agents empty accounts via TRANSFER + CASH_OUT; `isFlaggedFraud` is a simple >200k rule |
| Leakage note | Authors warn: do not use post-txn balances as detection features in the original framing |
| v1 use | **Primary public research trainer** for classic imbalance metrics + transfer/cash-out typology priors |
| Constraint | Sample for CI (e.g. stratified 200k–500k); full train offline/Docker optional profile |

### 2.2 BankSim (`ealaxi/banksim1`)

| Aspect | Assessment |
|--------|------------|
| Access | Kaggle; ~595k payment records |
| License | **CC BY-NC-SA 4.0** — **non-commercial** |
| Domain | Spanish bank payment simulation (merchant–customer) |
| v1 use | **Optional secondary pipeline** for portfolio research notebooks |
| Constraint | Do not ship BankSim-derived model weights in a commercial product without legal review; document NC in README |

### 2.3 MoMTSim (Mendeley `zhj366m53p`)

| Aspect | Assessment |
|--------|------------|
| Access | Mendeley Data (CC BY 4.0 labeled CSV); simulator repo **GPL-3.0** |
| Domain | SSA mobile money; typologies include **SIM swap / ATO**, refund fraud, PII sharing |
| v1 use | **Strong typology prior** for Pakistan scenarios (SIM swap, ATO) — map concepts, do not claim Ugandan stats = Pakistan |
| Constraint | Prefer published CSV over embedding GPL simulator binary into our stack unless needed |

### 2.4 IEEE-CIS Fraud Detection

| Aspect | Assessment |
|--------|------------|
| Access | Kaggle competition / mirrors; large, identity+transaction joins |
| Domain | **Card-not-present e-commerce** (Vesta); anonymized US-centric features |
| Pakistan fit | **Weak** for Raast/IBFT/branchless |
| v1 use | **Optional benchmark only** (`pipelines/ieee_cis/`) — not default production scoring model |
| Constraint | Respect Kaggle competition rules; do not redistribute bulk data in git |

### 2.5 SBP / FMU public materials

| Source | Allowed use | Forbidden use |
|--------|-------------|---------------|
| SBP Payment Systems Reviews / quarterly reviews | Channel taxonomy, rough volume/value **mix targets** for synthetic generator calibration | Row-level training labels; claiming synthetic customers are real |
| FMU AML Act guidance / goAML STR automation circulars | Shape **STR draft fields**, investigation narrative sections, analyst checklist | Claiming official FMU certification; auto-filing STRs |

---

## 3. What becomes the “source of truth” for each job

```text
┌─────────────────────────────┐
│ Tier A — Public research    │  PaySim (primary), MoMTSim (typology),
│ CSV pipelines (separate)    │  BankSim (optional NC), IEEE-CIS (optional)
└──────────────┬──────────────┘
               │ feature ideas / baseline metrics / typology priors
               ▼
┌─────────────────────────────┐
│ Tier B — Official aggregates│  SBP PSR channel definitions & mix targets
│ (not txn rows)              │
└──────────────┬──────────────┘
               │ calibrate generator knobs (documented)
               ▼
┌─────────────────────────────┐
│ Tier C — PK synthetic graph │  ★ Default for E2E demo, investigation DB,
│ (is_synthetic=true)         │    ops feature model, agent tools
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│ Tier D — Real bank data     │  Adapter interface only in v1
│ (future authorized)         │  Never fabricate as Tier D
└─────────────────────────────┘
```

**ML strategy (constrained):**

1. **Ops model (default API scoring):** XGBoost trained on **Tier C** labeled synthetic PK scenarios with documented generation rules + leakage-safe features. Metrics clearly labeled `dataset=pk_synthetic_v1`.
2. **Research model(s):** Separate artifacts from PaySim (and optionally others) for methodology comparison pages — never mixed into one unlabeled metric.
3. No silent “merged mega-dataset.”

---

## 4. Agent architecture feasibility

Making all seven agents “equally intelligent LLMs” is **feasible but undesirable**: expensive, non-deterministic, hard to test, weak for regulators/analysts.

**Adopted hybrid model:**

| Agent | Implementation | Why |
|-------|----------------|-----|
| Investigation Coordinator | LangGraph + **conditional** LLM | Routing, gap analysis, when to loop |
| Customer Behavior | Python + SQL + stats | Deterministic PKR patterns, reproducible |
| IP Intelligence | TI APIs + Python | Facts from adapters; mock if no key |
| Device Investigation | Python + SQL | First-seen, trust, session joins |
| Transaction Analysis | SQL + Python | Channel-aware (Raast/IBFT/ATM/…) |
| Fraud Correlation | Evidence rules + **LLM assist** | Rules first for scores; LLM for narrative of conflicts |
| Report / STR draft | LLM + Pydantic structured output | Grounded on evidence IDs only |

This directly supports the five demo questions with traceable evidence.

---

## 5. Compliance feasibility (Pakistan)

| Requirement | v1 approach |
|-------------|-------------|
| STR (not US SAR) as primary regulatory concept | Internal investigation report + **STR preparation draft** |
| goAML | Field mapping / XML **template sketch** in docs; optional export stub later — **no live FMU submission** |
| Human approval | Mandatory interrupt before any “ready for compliance filing” status |
| Disclaimers | UI + docs: not SBP/FMU approved; synthetic data; draft only |

---

## 6. Engineering constraints (keep the system reliable)

1. **Scope control:** Prefer working E2E on Tier C + one research pipeline (PaySim) over four half-broken dataset integrations.
2. **CI size:** Full PaySim/MoMTSim not in git; download scripts + small fixtures for tests.
3. **Reproducibility:** Global `SYNTHETIC_SEED`; locked scenario packs 1–8.
4. **PII:** Hash/tokenize synthetic phone/CNIC-like IDs; **never** use CNIC or raw phone as ML features.
5. **Money:** `NUMERIC` / `Decimal`; default currency `PKR`.
6. **LLM optional path:** `LLM_PROVIDER=mock` must still produce structured STR drafts from templates so demos work offline.
7. **Explainability over cleverness:** SHAP for ML; evidence IDs for agents; rule traces for correlation.
8. **No irreversible actions:** No freezes, no FMU submit, no fund moves.

---

## 7. Explicit non-goals (v1)

- Official SBP/FMU certification or production goAML live integration  
- Claiming calibrated synthetic data = real Pakistani customers  
- Blind multi-dataset merge  
- Equal-LLM seven-agent swarm  
- US SAR as the primary filing metaphor  
- Inventing AbuseIPDB results when keys are missing  

---

## 8. Success criteria (refined)

For every suspicious demo transaction, the running system must answer:

1. **Why did the ML model flag this?** (probability, risk score, SHAP / top features)  
2. **What did each agent discover?** (structured findings per agent)  
3. **What evidence supports or contradicts suspicion?** (evidence records + correlation)  
4. **Why this investigation assessment?** (rule traces + correlation summary)  
5. **What should the analyst review before deciding?** (STR draft checklist + gaps + HITL actions)

---

## 9. Recommendation

**Proceed to redesigned Phase 1 documentation freeze**, then Phase 2 backend, with:

- Pakistan schema + STR HITL as core  
- Hybrid agents as core  
- Tier C synthetic generator as core  
- PaySim research pipeline as first public dataset  
- MoMTSim typology mapping as documentation + selective scenario inspiration  
- BankSim / IEEE-CIS as optional later pipelines  

Do **not** block Phase 2 on downloading every external dataset.
