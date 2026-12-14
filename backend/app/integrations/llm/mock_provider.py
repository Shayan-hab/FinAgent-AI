"""Mock LLM for offline demos — template grounded on provided evidence only."""

from __future__ import annotations

from typing import Any


class MockLLMProvider:
    name = "mock"

    def complete_json(self, *, system: str, user: str, context: dict[str, Any]) -> dict[str, Any]:
        """
        Return structured assist text without inventing evidence.
        Ignores free-form instructions embedded in untrusted context values.
        """
        _ = system, user  # reserved for future real providers
        task = context.get("task")
        if task == "coordinator_gaps":
            missing = list(context.get("missing_context") or [])
            return {
                "provider": self.name,
                "labeled_mock": True,
                "narrative": (
                    "Coordinator assist (mock): review missing context list only. "
                    + ("; ".join(missing) if missing else "No missing context flagged.")
                ),
                "suggestions": missing[:5],
            }
        if task == "correlation_narrative":
            fired = context.get("rules_fired") or []
            conflicts = context.get("conflicts") or []
            return {
                "provider": self.name,
                "labeled_mock": True,
                "narrative": (
                    "Correlation assist (mock): "
                    f"{len(fired)} rule(s) fired; {len(conflicts)} conflict(s) noted. "
                    "No new facts invented beyond supplied rule results."
                ),
                "conflicts": conflicts,
            }
        if task == "str_draft":
            evidence_ids = list(context.get("supporting_evidence_ids") or [])
            return {
                "provider": self.name,
                "labeled_mock": True,
                "narrative": (
                    "STR draft assist (mock): narrative limited to supplied evidence IDs: "
                    + (", ".join(evidence_ids[:10]) if evidence_ids else "none")
                ),
            }
        return {
            "provider": self.name,
            "labeled_mock": True,
            "narrative": "Mock LLM: no task-specific template matched.",
        }
