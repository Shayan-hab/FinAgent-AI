# Security Architecture (Pakistan Redesign)

## Principles

- Prototype for Pakistani FI workflows — not a certified AML product.  
- Least privilege agent tools (read-only).  
- Humans authorize STR-related dispositions.  
- Never auto-submit to FMU/goAML.  
- Never freeze accounts or move funds.  
- Synthetic data clearly labeled; no real CNIC/phone as ML features.

## AuthN / AuthZ

- Argon2/bcrypt passwords; JWT access + refresh.  
- Roles: `admin`, `fraud_analyst`, `investigator`, `viewer`.  
- Only `fraud_analyst` / `admin` approve or reject STR drafts.

## Data protection

- Parameterized SQL only.  
- Mask secrets and unnecessary PII in logs.  
- Hashed synthetic national-ID/phone if stored.  
- CORS allowlist; rate limits on auth/ingest.

## Agent safety

- Allowlisted tools; no arbitrary SQL/code.  
- External TI and free text = untrusted.  
- STR LLM grounded on evidence IDs; mock provider for offline.

## Audit

- Append-oriented audit for decisions and draft approvals.  
- Versioned `str_drafts`.

## Compliance disclaimer (must appear in UI/docs)

FinAgent-AI is **not** officially approved by SBP or FMU. STR outputs are **preparation drafts** for authorized bank compliance processes only.
