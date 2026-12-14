"""Compile the Pakistan investigation LangGraph."""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Any

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.workflows.checkpointer import get_checkpointer
from app.workflows.nodes import (
    additional_investigation,
    collect_agent_results,
    customer_behavior_node,
    device_investigation_node,
    evidence_validation,
    finalize_investigation,
    fraud_correlation_node,
    generate_internal_report_and_str_draft,
    human_review_node,
    initialize_investigation,
    ip_intel_node,
    route_after_correlation,
    route_after_human_review,
    transaction_auth_node,
    validate_transaction_context,
)
from app.workflows.state import InvestigationState


def _db_node(fn: Callable[..., dict[str, Any]], db: Session | None = None):
    """Bind a node that needs a SQLAlchemy session.

    If ``db`` is provided (tests), reuse it. Otherwise open a short-lived
    SessionLocal per invocation (safe for background threads).
    """

    def _wrapped(state: InvestigationState) -> dict[str, Any]:
        if db is not None:
            return fn(state, db=db)
        with SessionLocal() as session:
            return fn(state, db=session)

    return _wrapped


def build_investigation_graph(*, db: Session | None = None):
    """Build (uncompiled) investigation StateGraph.

    Pass ``db`` to pin a session for unit tests with mocks.
    """
    graph = StateGraph(InvestigationState)

    graph.add_node("initialize_investigation", initialize_investigation)
    graph.add_node("validate_transaction_context", validate_transaction_context)
    graph.add_node("customer_behavior", _db_node(customer_behavior_node, db))
    graph.add_node("ip_intel", _db_node(ip_intel_node, db))
    graph.add_node("device_investigation", _db_node(device_investigation_node, db))
    graph.add_node("transaction_auth", _db_node(transaction_auth_node, db))
    graph.add_node("collect_agent_results", collect_agent_results)
    graph.add_node("evidence_validation", evidence_validation)
    graph.add_node("fraud_correlation", fraud_correlation_node)
    graph.add_node("additional_investigation", additional_investigation)
    graph.add_node("generate_str", generate_internal_report_and_str_draft)
    graph.add_node("human_review", human_review_node)
    graph.add_node("finalize", finalize_investigation)

    graph.add_edge(START, "initialize_investigation")
    graph.add_edge("initialize_investigation", "validate_transaction_context")

    # Parallel fan-out of the four deterministic data agents
    graph.add_edge("validate_transaction_context", "customer_behavior")
    graph.add_edge("validate_transaction_context", "ip_intel")
    graph.add_edge("validate_transaction_context", "device_investigation")
    graph.add_edge("validate_transaction_context", "transaction_auth")

    graph.add_edge("customer_behavior", "collect_agent_results")
    graph.add_edge("ip_intel", "collect_agent_results")
    graph.add_edge("device_investigation", "collect_agent_results")
    graph.add_edge("transaction_auth", "collect_agent_results")

    graph.add_edge("collect_agent_results", "evidence_validation")
    graph.add_edge("evidence_validation", "fraud_correlation")

    graph.add_conditional_edges(
        "fraud_correlation",
        route_after_correlation,
        {
            "additional_investigation": "additional_investigation",
            "generate_str": "generate_str",
        },
    )
    # Extra pass re-runs the parallel data agents once, then correlates again
    graph.add_edge("additional_investigation", "customer_behavior")
    graph.add_edge("additional_investigation", "ip_intel")
    graph.add_edge("additional_investigation", "device_investigation")
    graph.add_edge("additional_investigation", "transaction_auth")

    graph.add_edge("generate_str", "human_review")
    graph.add_conditional_edges(
        "human_review",
        route_after_human_review,
        {
            "additional_investigation": "additional_investigation",
            "finalize": "finalize",
        },
    )
    graph.add_edge("finalize", END)
    return graph


def compile_investigation_graph(*, db: Session | None = None, checkpointer=None):
    saver = checkpointer if checkpointer is not None else get_checkpointer()
    return build_investigation_graph(db=db).compile(checkpointer=saver)


@lru_cache
def get_compiled_graph():
    """Process-wide compiled graph using the shared in-memory checkpointer."""
    return compile_investigation_graph()


def reset_compiled_graph_for_tests() -> None:
    get_compiled_graph.cache_clear()
