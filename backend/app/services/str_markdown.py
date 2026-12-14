"""Render Pakistan STR preparation drafts to Markdown (export/display only)."""

from __future__ import annotations

from typing import Any


def render_str_markdown(content: dict[str, Any] | None) -> str:
    data = content or {}
    lines: list[str] = [
        "# STR Preparation Draft",
        "",
        f"**Status:** {data.get('status_label', 'DRAFT — not submitted to FMU')}",
        f"**Template:** {data.get('template_id', 'pk_fmu_str_prep_v1')}",
        f"**Case reference:** {data.get('case_reference') or 'n/a'}",
        "",
        "> Not an SBP/FMU-approved filing. Never auto-submitted to FMU.",
        "",
        "## Transaction summary",
    ]
    txn = data.get("transaction_summary") or {}
    if txn:
        for key, value in txn.items():
            lines.append(f"- **{key}:** {value}")
    else:
        lines.append("- _(none)_")

    lines.extend(["", "## Customer summary"])
    cust = data.get("customer_summary") or {}
    if cust:
        for key, value in cust.items():
            lines.append(f"- **{key}:** {value}")
    else:
        lines.append("- _(none)_")

    lines.extend(["", "## Reason for suspicion"])
    reasons = data.get("reason_for_suspicion") or []
    lines.extend([f"- {r}" for r in reasons] or ["- _(none)_"])

    lines.extend(["", "## ML prediction"])
    ml = data.get("ml_prediction") or {}
    if ml:
        for key, value in ml.items():
            lines.append(f"- **{key}:** {value}")
    else:
        lines.append("- _(none)_")

    lines.extend(["", "## Supporting evidence IDs"])
    lines.extend([f"- `{eid}`" for eid in (data.get("supporting_evidence_ids") or [])] or ["- _(none)_"])

    lines.extend(["", "## Contradicting indicators"])
    lines.extend(
        [f"- {x}" for x in (data.get("contradicting_evidence_ids") or [])] or ["- _(none)_"]
    )

    lines.extend(["", "## Chronology"])
    lines.extend([f"- {c}" for c in (data.get("chronology") or [])] or ["- _(none)_"])

    lines.extend(["", "## Missing information"])
    lines.extend([f"- {m}" for m in (data.get("missing_information") or [])] or ["- _(none)_"])

    lines.extend(
        [
            "",
            f"## Risk assessment",
            str(data.get("risk_assessment") or "inconclusive"),
            "",
            "## Analyst checklist",
        ]
    )
    lines.extend([f"- [ ] {item}" for item in (data.get("analyst_checklist") or [])] or ["- _(none)_"])

    disclaimer = data.get("disclaimer") or (
        "Synthetic/demo investigation draft. Not an SBP/FMU-approved filing."
    )
    lines.extend(["", "## Disclaimer", disclaimer, ""])
    return "\n".join(lines)
