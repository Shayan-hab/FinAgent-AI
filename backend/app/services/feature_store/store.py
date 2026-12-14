"""Redis-backed feature store with PostgreSQL fallback."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any
from uuid import UUID

from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy.orm import Session

from app.database.redis_client import get_redis
from app.repositories import feature_repository as repo
from app.services.feature_store.keys import (
    FEATURE_SCHEMA_VERSION,
    TTL_BENEFICIARIES,
    TTL_CHANNEL_STATS,
    TTL_CUSTOMER_FEATURES,
    TTL_IP_REPUTATION,
    TTL_KNOWN_DEVICES,
    TTL_RECENT_TRANSACTIONS,
    TTL_TRANSACTION_PREDICTION,
    beneficiaries_key,
    channel_stats_key,
    customer_features_key,
    customer_invalidation_keys,
    ip_reputation_key,
    known_devices_key,
    recent_transactions_key,
    transaction_prediction_key,
)

logger = logging.getLogger(__name__)


class FeatureStore:
    """
    Cache layer for scoring features.

    - Never treats Redis as source of truth for money/cases.
    - On miss or Redis outage: fall back to PostgreSQL builders.
    - Cached payloads include schema_version + computed_at for staleness checks.
    """

    def __init__(self, client: Redis | None = None) -> None:
        self._client = client

    @property
    def client(self) -> Redis:
        if self._client is None:
            self._client = get_redis()
        return self._client

    def _get_json(self, key: str) -> dict[str, Any] | None:
        try:
            raw = self.client.get(key)
        except RedisError as exc:
            logger.warning("redis_get_failed key=%s error=%s", key, exc)
            return None
        if raw is None:
            return None
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("redis_invalid_json key=%s", key)
            return None
        if not isinstance(data, dict):
            return None
        if data.get("schema_version") != FEATURE_SCHEMA_VERSION:
            logger.info("redis_schema_mismatch key=%s — treating as miss", key)
            return None
        data["cache_hit"] = True
        data["cache_key"] = key
        return data

    def _set_json(self, key: str, payload: dict[str, Any], ttl_seconds: int) -> bool:
        body = {**payload, "schema_version": FEATURE_SCHEMA_VERSION}
        try:
            self.client.setex(key, ttl_seconds, json.dumps(body, default=str))
            return True
        except RedisError as exc:
            logger.warning("redis_set_failed key=%s error=%s", key, exc)
            return False

    def delete_keys(self, keys: list[str]) -> int:
        if not keys:
            return 0
        try:
            return int(self.client.delete(*keys))
        except RedisError as exc:
            logger.warning("redis_delete_failed error=%s", exc)
            return 0

    def invalidate_customer(self, customer_id: UUID | str) -> int:
        return self.delete_keys(customer_invalidation_keys(customer_id))

    def get_customer_features(
        self,
        db: Session,
        customer_id: UUID,
        *,
        as_of: datetime | None = None,
        device_fingerprint: str | None = None,
        source_ip: str | None = None,
        beneficiary_account_ref: str | None = None,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        """
        Return customer scoring features.

        Context-sensitive flags (new device / IP / beneficiary) are always
        recomputed against Postgres for the current txn context when those
        arguments are provided — cached base averages may still be reused.
        """
        key = customer_features_key(customer_id)
        cached = None if force_refresh else self._get_json(key)

        # Always rebuild when txn context is supplied so first-seen flags are correct.
        needs_context = any([device_fingerprint, source_ip, beneficiary_account_ref, as_of])
        if cached is not None and not needs_context:
            return cached

        fresh = repo.build_customer_features(
            db,
            customer_id,
            as_of=as_of,
            device_fingerprint=device_fingerprint,
            source_ip=source_ip,
            beneficiary_account_ref=beneficiary_account_ref,
        )
        # Cache the base snapshot without one-off context when no context args
        if not needs_context:
            self._set_json(key, {**fresh, "cache_hit": False}, TTL_CUSTOMER_FEATURES)
        else:
            # Still warm a base cache without context-specific flags for future reads
            base = repo.build_customer_features(db, customer_id, as_of=as_of)
            self._set_json(key, {**base, "cache_hit": False}, TTL_CUSTOMER_FEATURES)
        fresh["cache_hit"] = False
        fresh["cache_key"] = key
        return fresh

    def get_recent_transactions(self, db: Session, customer_id: UUID, *, force_refresh: bool = False) -> dict[str, Any]:
        key = recent_transactions_key(customer_id)
        if not force_refresh:
            cached = self._get_json(key)
            if cached is not None:
                return cached
        fresh = repo.build_recent_transactions(db, customer_id)
        self._set_json(key, fresh, TTL_RECENT_TRANSACTIONS)
        fresh["cache_hit"] = False
        return fresh

    def get_known_devices(self, db: Session, customer_id: UUID, *, force_refresh: bool = False) -> dict[str, Any]:
        key = known_devices_key(customer_id)
        if not force_refresh:
            cached = self._get_json(key)
            if cached is not None:
                return cached
        fresh = repo.build_known_devices(db, customer_id)
        self._set_json(key, fresh, TTL_KNOWN_DEVICES)
        fresh["cache_hit"] = False
        return fresh

    def get_beneficiaries(self, db: Session, customer_id: UUID, *, force_refresh: bool = False) -> dict[str, Any]:
        key = beneficiaries_key(customer_id)
        if not force_refresh:
            cached = self._get_json(key)
            if cached is not None:
                return cached
        fresh = repo.build_beneficiaries(db, customer_id)
        self._set_json(key, fresh, TTL_BENEFICIARIES)
        fresh["cache_hit"] = False
        return fresh

    def cache_ip_reputation(self, ip_address: str, payload: dict[str, Any]) -> bool:
        body = {
            **payload,
            "ip": ip_address,
            "source": payload.get("source", "threat_intel"),
        }
        return self._set_json(ip_reputation_key(ip_address), body, TTL_IP_REPUTATION)

    def get_ip_reputation(self, ip_address: str) -> dict[str, Any] | None:
        return self._get_json(ip_reputation_key(ip_address))

    def cache_prediction(self, transaction_id: UUID | str, prediction: dict[str, Any]) -> bool:
        body = {**prediction, "transaction_id": str(transaction_id)}
        return self._set_json(
            transaction_prediction_key(transaction_id),
            body,
            TTL_TRANSACTION_PREDICTION,
        )

    def get_cached_prediction(self, transaction_id: UUID | str) -> dict[str, Any] | None:
        return self._get_json(transaction_prediction_key(transaction_id))

    def cache_channel_stats(self, customer_id: UUID | str, stats: dict[str, Any]) -> bool:
        return self._set_json(channel_stats_key(customer_id), stats, TTL_CHANNEL_STATS)

    def scoring_feature_overlay(
        self,
        db: Session,
        customer_id: UUID,
        *,
        amount_pkr: float,
        transaction_channel: str,
        payment_rail: str,
        transaction_type: str,
        as_of: datetime | None = None,
        device_fingerprint: str | None = None,
        source_ip: str | None = None,
        beneficiary_account_ref: str | None = None,
        request_overrides: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Merge Redis/Postgres customer features with current transaction fields
        for ML scoring. Explicit request overrides win (client-supplied demo features).
        """
        features = self.get_customer_features(
            db,
            customer_id,
            as_of=as_of,
            device_fingerprint=device_fingerprint,
            source_ip=source_ip,
            beneficiary_account_ref=beneficiary_account_ref,
        )
        avg = float(features.get("customer_average_transaction_amount") or 0.0)
        deviation = 0.0 if avg <= 0 else (amount_pkr - avg) / max(avg, 1.0)
        merged: dict[str, Any] = {
            "transaction_amount_pkr": amount_pkr,
            "amount": amount_pkr,
            "transaction_channel": transaction_channel,
            "payment_rail": payment_rail,
            "transaction_type": transaction_type,
            "customer_average_transaction_amount": avg,
            "customer_transaction_velocity": features.get("customer_transaction_velocity", 0),
            "transaction_amount_deviation": deviation,
            "account_age_days": features.get("account_age_days", 365),
            "failed_login_count": features.get("failed_login_count", 0),
            "otp_failure_count": features.get("otp_failure_count", 0),
            "new_device_indicator": features.get("new_device_indicator", 0),
            "device_first_seen": features.get("device_first_seen", 0),
            "ip_first_seen": features.get("ip_first_seen", 0),
            "beneficiary_first_seen": features.get("beneficiary_first_seen", 0),
            "unusual_transaction_hour": features.get("unusual_transaction_hour", 0),
            "unusual_location_indicator": features.get("unusual_location_indicator", 0),
            "account_transfer_frequency": features.get("account_transfer_frequency", 0),
            "beneficiary_count_24h": features.get("beneficiary_count_24h", 0),
            "previous_suspicious_activity": features.get("previous_suspicious_activity", 0),
            "sender_receiver_relationship": features.get("sender_receiver_relationship", "known"),
            "feature_source": "redis+postgres" if features.get("cache_hit") else "postgresql",
            "feature_cache_hit": bool(features.get("cache_hit")),
        }
        overrides = request_overrides or {}
        for key, value in overrides.items():
            if value is not None:
                merged[key] = value
        return merged


_store: FeatureStore | None = None


def get_feature_store() -> FeatureStore:
    global _store
    if _store is None:
        _store = FeatureStore()
    return _store
