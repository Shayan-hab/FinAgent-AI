"""Process-local LangGraph checkpointer (Phase 6).

Production durability can move to Postgres/Redis checkpointers in a later phase.
"""

from __future__ import annotations

from functools import lru_cache

from langgraph.checkpoint.memory import InMemorySaver


@lru_cache
def get_checkpointer() -> InMemorySaver:
    return InMemorySaver()


def reset_checkpointer_for_tests() -> None:
    """Drop the cached saver so tests start from a clean slate."""
    get_checkpointer.cache_clear()
