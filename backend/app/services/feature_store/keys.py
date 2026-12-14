"""Versioned Redis key patterns and TTL policies.

PostgreSQL remains the authoritative store. Redis is cache/feature store only.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


FEATURE_SCHEMA_VERSION = "v1"


@dataclass(frozen=True)
class KeySpec:
    pattern: str
    ttl_seconds: int
    description: str


# TTL policies (seconds)
TTL_CUSTOMER_FEATURES = 15 * 60
TTL_RECENT_TRANSACTIONS = 5 * 60
TTL_KNOWN_DEVICES = 30 * 60
TTL_BENEFICIARIES = 30 * 60
TTL_CHANNEL_STATS = 15 * 60
TTL_IP_REPUTATION = 60 * 60
TTL_TRANSACTION_PREDICTION = 24 * 60 * 60


def customer_features_key(customer_id: UUID | str) -> str:
    return f"customer:{customer_id}:features:{FEATURE_SCHEMA_VERSION}"


def recent_transactions_key(customer_id: UUID | str) -> str:
    return f"customer:{customer_id}:recent_transactions:{FEATURE_SCHEMA_VERSION}"


def known_devices_key(customer_id: UUID | str) -> str:
    return f"customer:{customer_id}:known_devices:{FEATURE_SCHEMA_VERSION}"


def beneficiaries_key(customer_id: UUID | str) -> str:
    return f"customer:{customer_id}:beneficiaries:{FEATURE_SCHEMA_VERSION}"


def channel_stats_key(customer_id: UUID | str) -> str:
    return f"customer:{customer_id}:channel_stats:{FEATURE_SCHEMA_VERSION}"


def ip_reputation_key(ip_address: str) -> str:
    return f"ip:{ip_address}:reputation:{FEATURE_SCHEMA_VERSION}"


def transaction_prediction_key(transaction_id: UUID | str) -> str:
    return f"transaction:{transaction_id}:prediction:{FEATURE_SCHEMA_VERSION}"


def customer_invalidation_keys(customer_id: UUID | str) -> list[str]:
    """Keys to clear when customer profile / devices / beneficiaries change."""
    return [
        customer_features_key(customer_id),
        recent_transactions_key(customer_id),
        known_devices_key(customer_id),
        beneficiaries_key(customer_id),
        channel_stats_key(customer_id),
    ]
