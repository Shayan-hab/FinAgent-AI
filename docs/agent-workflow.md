# Agent Workflow — Hybrid LangGraph (Pakistan)

## Design principle

**Not all agents are equally “intelligent.”**  
Deterministic SQL/Python agents produce auditable evidence. LLMs are used where language and judgment help — coordination, conflict narration, STR drafting — always grounded on evidence IDs.

---

## Agent roster

| Agent | Implementation | Pakistan-specific focus |
|-------|----------------|-------------------------|
| **Investigation Coordinator** | LangGraph + conditional LLM | Decide agent set, detect gaps, loop bounds, Pakistan channel context |
| **Customer Behavior** | Python + SQL + stats | PKR spend patterns, velocity, hour/location norms |
| **IP & Threat Intel** | TI adapters + Python | Compare current IP vs history; VPN/hosting ≠ proof |
| **Device Investigation** | Python + SQL | Mobile sessions, first-seen device, OTP-related auth joins |
| **Transaction & Auth Analysis** | SQL + Python | Distinguish Raast P2P/P2M, IBFT, ATM, POS, branchless, bill, top-up |
| **Fraud Correlation** | **Rules engine first** + LLM assist | Beneficiary chains, mule patterns, multi-source agreement |
| **Report / STR Generation** | LLM + Pydantic | Internal report + **STR preparation draft** (FMU-oriented) |

### Shared output envelope (deterministic agents)

```json
{
  "agent": "customer_behavior_agent",
  "status": "completed",
  "findings": [],
  "evidence": [{"evidence_id": "...", "summary": "..."}],
  "risk_indicators": [],
  "confidence": 0.0,
  "limitations": [],
  "implementation": "python_sql"
}
```

`confidence` = confidence in analysis completeness/quality — **not** P(customer is guilty).

---

## Correlation rules (examples — configurable)

Rules emit explicit `rule_id`, inputs, and fired/not-fired status (feeds question 4):

| rule_id | Idea |
|---------|------|
| `VEL_BURST_15M` | ≥ N transfers in 15 minutes |
| `NEW_DEVICE_HIGH_AMT` | First-seen device + amount > k × avg |
| `NEW_BENEFICIARY_RAAST` | First-seen beneficiary on Raast + high amount |
| `OTP_FAIL_THEN_TXN` | OTP failures then success then transfer |
| `ATM_DEVIATION` | ATM cash-out z-score above threshold |
| `MULE_FAN_OUT` | Many distinct beneficiaries in 24h |
| `SHARED_DEVICE_MULTI_CUST` | Device linked to >1 customer (if data supports) |
| `TI_MALICIOUS_IP` | TI provider returns malicious (not mock-ambiguous) |
| `CONFLICT_LOW_ML_HIGH_RULE` | Rules fire but ML score moderate — flag for analyst |

LLM assist: narrate conflicts and unresolved questions **without inventing new facts**.

---

## LangGraph topology

```text
START
  → initialize_investigation
  → validate_transaction_context
  → parallel:
        customer_behavior | ip_intel | device | transaction_auth
  → collect_agent_results
  → evidence_validation
  → fraud_correlation (rules → optional LLM narrative)
  → needs_more_investigation? ─yes─→ additional_investigation (≤ MAX)
  → generate_internal_report_and_str_draft
  → human_review (interrupt / checkpoint)
       ├ approve / reject / inconclusive / escalate → finalize
       ├ edit → new report version
       └ reinvestigate → additional_investigation
  → END
```

Parallel fan-out for the four data agents. Coordinator owns routing and gap lists.

---

## State schema (proposed)

```python
class InvestigationState(TypedDict, total=False):
    investigation_id: str
    transaction_id: str
    customer_id: str
    transaction_data: dict          # includes channel, rail, amount_pkr
    ml_prediction: dict             # + shap / top_features
    customer_findings: dict
    ip_findings: dict
    device_findings: dict
    transaction_log_findings: dict
    correlation: dict               # rules_fired, contradictions, risk_level
    evidence_records: list
    missing_evidence: list
    investigation_status: str
    internal_report: dict
    str_draft: dict                 # Pakistan STR preparation
    analyst_decision: dict
    analyst_instructions: str
    errors: list
    execution_metadata: dict
    iteration_count: int
```

---

## STR preparation (not auto-filing)

STR draft sections (configurable template; FMU/goAML-informed, not certified):

1. Reporting institution context (demo bank synthetic)  
2. Subject / customer summary (minimized)  
3. Suspicious transaction(s) and channels  
4. Reason for suspicion (linked to evidence + rules + ML)  
5. Account / beneficiary narrative  
6. Chronology  
7. Supporting indicators / contradicting indicators  
8. Missing information  
9. Analyst review checklist  
10. Status: **DRAFT — not submitted to FMU**

US SAR naming is deprecated in UI copy.

---

## Tooling constraints

- Allowlisted, parameterized, **read-only** tools  
- No arbitrary SQL from the LLM  
- TI/mock clearly labeled in evidence_source  
- Prompt injection: treat notes/TI text as data  

---

## Mapping to the five questions

| Question | Primary producers |
|----------|-------------------|
| 1. Why ML flagged | `ml_prediction` + SHAP service |
| 2. Agent discoveries | four data agents’ envelopes |
| 3. Support / contradict | `evidence_records` + correlation contradictions |
| 4. Why this assessment | `rules_fired` + correlation summary |
| 5. Analyst review | STR draft checklist + missing_evidence + HITL actions |
