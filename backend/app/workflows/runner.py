"""Invoke / resume the investigation LangGraph with checkpointing."""

from __future__ import annotations

import logging
import threading
from typing import Any
from uuid import UUID

from langgraph.types import Command
from sqlalchemy.orm import Session

from app.core.enums import InvestigationStatus
from app.database.session import SessionLocal
from app.models.investigation import Investigation
from app.services.investigation_persist import (
    bundle_from_graph_state,
    persist_agent_bundle,
    thread_id_for_investigation,
)
from app.services.investigation_runner import build_context_from_db
from app.workflows.graph import compile_investigation_graph, get_compiled_graph
from app.workflows.state import InvestigationState

logger = logging.getLogger(__name__)

_jobs_lock = threading.Lock()
_jobs: dict[str, dict[str, Any]] = {}


def _interrupt_payload(result: dict[str, Any]) -> list[Any]:
    raw = result.get("__interrupt__") or []
    out: list[Any] = []
    for item in raw:
        value = getattr(item, "value", item)
        out.append(value)
    return out


def initial_state_from_context(
    *,
    investigation_id: UUID,
    transaction_id: UUID,
    customer_id: UUID,
    transaction_data: dict[str, Any],
    ml_prediction: dict[str, Any] | None = None,
    demo_scenario_id: str | None = None,
    analyst_instructions: str | None = None,
) -> InvestigationState:
    state: InvestigationState = {
        "investigation_id": str(investigation_id),
        "transaction_id": str(transaction_id),
        "customer_id": str(customer_id),
        "transaction_data": transaction_data,
        "ml_prediction": ml_prediction or {},
        "iteration_count": 0,
        "errors": [],
        "evidence_records": [],
        "missing_evidence": [],
        "execution_metadata": {},
    }
    if demo_scenario_id:
        state["demo_scenario_id"] = demo_scenario_id
    if analyst_instructions:
        state["analyst_instructions"] = analyst_instructions
    return state


def _config(thread_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id}}


def invoke_until_interrupt(
    state: InvestigationState,
    *,
    thread_id: str,
    graph=None,
) -> dict[str, Any]:
    app = graph or get_compiled_graph()
    result = app.invoke(state, config=_config(thread_id))
    interrupts = _interrupt_payload(result)
    clean = {k: v for k, v in result.items() if k != "__interrupt__"}
    return {
        "state": clean,
        "interrupted": bool(interrupts),
        "interrupts": interrupts,
        "thread_id": thread_id,
        "bundle": bundle_from_graph_state(clean),
    }


def resume_investigation(
    thread_id: str,
    decision: dict[str, Any] | str,
    *,
    graph=None,
) -> dict[str, Any]:
    app = graph or get_compiled_graph()
    result = app.invoke(Command(resume=decision), config=_config(thread_id))
    interrupts = _interrupt_payload(result)
    clean = {k: v for k, v in result.items() if k != "__interrupt__"}
    return {
        "state": clean,
        "interrupted": bool(interrupts),
        "interrupts": interrupts,
        "thread_id": thread_id,
        "bundle": bundle_from_graph_state(clean),
    }


def get_workflow_snapshot(thread_id: str, *, graph=None) -> dict[str, Any]:
    app = graph or get_compiled_graph()
    snap = app.get_state(_config(thread_id))
    interrupts = []
    for task in snap.tasks or ():
        for item in task.interrupts or ():
            interrupts.append(getattr(item, "value", item))
    return {
        "thread_id": thread_id,
        "values": dict(snap.values or {}),
        "next": list(snap.next or ()),
        "interrupts": interrupts,
        "tasks": [getattr(t, "name", str(t)) for t in (snap.tasks or ())],
    }


def _set_job(thread_id: str, **fields: Any) -> None:
    with _jobs_lock:
        job = _jobs.get(thread_id) or {}
        job.update(fields)
        _jobs[thread_id] = job


def get_job_status(thread_id: str) -> dict[str, Any] | None:
    with _jobs_lock:
        job = _jobs.get(thread_id)
        return dict(job) if job else None


def run_investigation_graph_sync(
    db: Session,
    inv: Investigation,
    *,
    demo_scenario_id: str | None = None,
    graph=None,
) -> dict[str, Any]:
    """Run graph to HITL interrupt, persist outputs, return summary."""
    thread_id = thread_id_for_investigation(inv.id)
    inv.langgraph_thread_id = thread_id
    inv.investigation_status = InvestigationStatus.RUNNING.value
    db.flush()

    ctx = build_context_from_db(
        db, transaction_id=inv.transaction_id, investigation_id=inv.id
    )
    state = initial_state_from_context(
        investigation_id=inv.id,
        transaction_id=inv.transaction_id,
        customer_id=ctx.customer_id,
        transaction_data=ctx.transaction_data,
        ml_prediction=ctx.ml_prediction,
        demo_scenario_id=demo_scenario_id,
        analyst_instructions=ctx.analyst_instructions,
    )

    # Prefer a graph bound to this request session when provided by caller/tests
    app = graph or compile_investigation_graph(db=db)
    outcome = invoke_until_interrupt(state, thread_id=thread_id, graph=app)
    bundle = outcome["bundle"]
    persist_agent_bundle(db, inv, bundle)
    inv.langgraph_thread_id = thread_id
    db.commit()

    return {
        "investigation_id": str(inv.id),
        "status": inv.investigation_status,
        "investigation_risk_level": inv.investigation_risk_level,
        "missing_evidence": bundle.get("missing_evidence"),
        "needs_more_investigation": bundle.get("needs_more_investigation"),
        "orchestration": "langgraph",
        "thread_id": thread_id,
        "interrupted": outcome["interrupted"],
        "interrupts": outcome["interrupts"],
        "iteration_count": bundle.get("iteration_count"),
        "str_draft_status": "draft",
    }


def _background_worker(investigation_id: UUID, demo_scenario_id: str | None = None) -> None:
    thread_id = thread_id_for_investigation(investigation_id)
    _set_job(thread_id, status="running", error=None)
    try:
        with SessionLocal() as db:
            inv = db.get(Investigation, investigation_id)
            if inv is None:
                _set_job(thread_id, status="failed", error="investigation_not_found")
                return
            result = run_investigation_graph_sync(
                db, inv, demo_scenario_id=demo_scenario_id, graph=None
            )
            _set_job(
                thread_id,
                status="awaiting_review" if result.get("interrupted") else result.get("status"),
                result=result,
                error=None,
            )
    except Exception as exc:  # noqa: BLE001
        logger.exception("background_investigation_failed thread_id=%s", thread_id)
        _set_job(thread_id, status="failed", error=str(exc))
        try:
            with SessionLocal() as db:
                inv = db.get(Investigation, investigation_id)
                if inv:
                    inv.investigation_status = InvestigationStatus.PENDING.value
                    db.commit()
        except Exception:  # noqa: BLE001
            logger.exception("failed_to_reset_investigation_status")


def start_investigation_background(
    investigation_id: UUID,
    *,
    demo_scenario_id: str | None = None,
) -> dict[str, Any]:
    thread_id = thread_id_for_investigation(investigation_id)
    _set_job(thread_id, status="queued", investigation_id=str(investigation_id))
    worker = threading.Thread(
        target=_background_worker,
        args=(investigation_id, demo_scenario_id),
        name=f"finagent-inv-{investigation_id}",
        daemon=True,
    )
    worker.start()
    _set_job(thread_id, status="running")
    return {
        "investigation_id": str(investigation_id),
        "thread_id": thread_id,
        "status": InvestigationStatus.RUNNING.value,
        "orchestration": "langgraph_background",
    }
