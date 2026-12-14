# Product roadmap

FinAgent-AI v1 delivers a complete Pakistan-calibrated investigation workbench: scoring, hybrid agents, LangGraph orchestration, STR HITL, UI, security controls, and Docker packaging.

## Near-term enhancements

- Durable LangGraph checkpointer (Postgres or Redis)
- Production LLM adapters (OpenAI/Anthropic) behind the existing safety wrapper
- Live threat-intelligence providers with clear mock labeling retained for demos
- Bank SSO / OIDC integration for the analyst workbench
- Expanded E2E coverage in CI (Compose service health + pipeline job)

## Medium-term

- Tier D bank onboarding playbook: feature mapping, model swap, evaluation gates
- Offline STR template export packs for compliance teams
- Richer audit export and case timeline UI
- Optional PaySim research model dashboard (clearly separated from ops model)

## Explicitly out of scope (unless a bank program owns it)

- Automatic FMU / goAML submission
- Claiming SBP or FMU certification
- Treating public research datasets as Pakistani ground truth
- Freezing accounts or moving funds from the investigation platform
