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
- Mask secrets and unnecessary PII in logs (`app.core.masking`, JSON log formatter).  
- Hashed synthetic national-ID/phone if stored.  
- CORS allowlist; rate limits on auth/login, refresh, ingest, and general API (`RateLimitMiddleware`).  
- Security headers: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store`.  
- Request `X-Correlation-ID` propagated on every response.

## Observability (Phase 9)

- Optional OpenTelemetry via `OTEL_ENABLED` + `OTEL_EXPORTER_OTLP_ENDPOINT`.  
- Optional LangSmith tracing via `LANGSMITH_TRACING` + `LANGSMITH_API_KEY` (off by default).  
- Structured JSON logs with PII/secret redaction.

## Agent safety

- Allowlisted tools; no arbitrary SQL/code.  
- External TI and free text = untrusted.  
- STR LLM grounded on evidence IDs; mock provider for offline.  
- Prompt-injection hardening: untrusted fields wrapped as `UNTRUSTED_DATA`; injection phrases neutralized before LLM (`app.integrations.llm.safety`).

## Audit

- Append-oriented audit for decisions and draft approvals.  
- Versioned `str_drafts`.

## Compliance disclaimer (must appear in UI/docs)

FinAgent-AI is **not** officially approved by SBP or FMU. STR outputs are **preparation drafts** for authorized bank compliance processes only.
