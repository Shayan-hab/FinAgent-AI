"""Phase 4: Redis feature store unit tests (fakeredis)."""

from __future__ import annotations

from unittest.mock import MagicMock
from uuid import uuid4

import fakeredis

from app.services.feature_store.keys import (
    FEATURE_SCHEMA_VERSION,
    customer_features_key,
    customer_invalidation_keys,
    transaction_prediction_key,
)
from app.services.feature_store.store import FeatureStore


def test_cache_roundtrip_and_schema_version() -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    store = FeatureStore(client=client)
    customer_id = uuid4()
    key = customer_features_key(customer_id)

    assert store._get_json(key) is None
    ok = store._set_json(
        key,
        {
            "customer_id": str(customer_id),
            "customer_average_transaction_amount": 12000.0,
            "source": "postgresql",
        },
        ttl_seconds=60,
    )
    assert ok is True
    cached = store._get_json(key)
    assert cached is not None
    assert cached["cache_hit"] is True
    assert cached["schema_version"] == FEATURE_SCHEMA_VERSION
    assert cached["customer_average_transaction_amount"] == 12000.0


def test_schema_mismatch_treated_as_miss() -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    store = FeatureStore(client=client)
    key = customer_features_key(uuid4())
    client.set(key, '{"schema_version":"v0","value":1}')
    assert store._get_json(key) is None


def test_invalidate_customer_deletes_versioned_keys() -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    store = FeatureStore(client=client)
    customer_id = uuid4()
    for key in customer_invalidation_keys(customer_id):
        client.set(key, '{"schema_version":"v1"}')
    deleted = store.invalidate_customer(customer_id)
    assert deleted == len(customer_invalidation_keys(customer_id))
    for key in customer_invalidation_keys(customer_id):
        assert client.get(key) is None


def test_prediction_cache() -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    store = FeatureStore(client=client)
    txn_id = uuid4()
    assert store.get_cached_prediction(txn_id) is None
    store.cache_prediction(txn_id, {"risk_score": 91, "fraud_probability": 0.91})
    cached = store.get_cached_prediction(txn_id)
    assert cached is not None
    assert cached["risk_score"] == 91
    assert cached["cache_hit"] is True
    assert client.ttl(transaction_prediction_key(txn_id)) > 0


def test_get_customer_features_falls_back_to_postgres_builder(monkeypatch) -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    store = FeatureStore(client=client)
    customer_id = uuid4()
    fake_payload = {
        "schema_version": "v1",
        "customer_id": str(customer_id),
        "customer_average_transaction_amount": 5000.0,
        "customer_transaction_velocity": 2,
        "source": "postgresql",
        "stale": False,
    }

    monkeypatch.setattr(
        "app.services.feature_store.store.repo.build_customer_features",
        lambda *args, **kwargs: dict(fake_payload),
    )
    db = MagicMock()
    first = store.get_customer_features(db, customer_id)
    assert first["cache_hit"] is False
    assert first["customer_average_transaction_amount"] == 5000.0

    second = store.get_customer_features(db, customer_id)
    assert second["cache_hit"] is True
    assert second["customer_average_transaction_amount"] == 5000.0


def test_scoring_overlay_merges_amount_deviation(monkeypatch) -> None:
    client = fakeredis.FakeRedis(decode_responses=True)
    store = FeatureStore(client=client)
    customer_id = uuid4()
    monkeypatch.setattr(
        "app.services.feature_store.store.repo.build_customer_features",
        lambda *args, **kwargs: {
            "schema_version": "v1",
            "customer_id": str(customer_id),
            "customer_average_transaction_amount": 10000.0,
            "customer_transaction_velocity": 1,
            "account_age_days": 200,
            "failed_login_count": 0,
            "otp_failure_count": 0,
            "new_device_indicator": 0,
            "device_first_seen": 0,
            "ip_first_seen": 0,
            "beneficiary_first_seen": 0,
            "unusual_transaction_hour": 0,
            "unusual_location_indicator": 0,
            "account_transfer_frequency": 0,
            "beneficiary_count_24h": 0,
            "previous_suspicious_activity": 0,
            "sender_receiver_relationship": "known",
            "source": "postgresql",
        },
    )
    merged = store.scoring_feature_overlay(
        MagicMock(),
        customer_id,
        amount_pkr=25000.0,
        transaction_channel="raast_p2p",
        payment_rail="raast",
        transaction_type="transfer",
    )
    assert merged["transaction_amount_pkr"] == 25000.0
    assert merged["transaction_amount_deviation"] == 1.5
    assert merged["transaction_channel"] == "raast_p2p"
