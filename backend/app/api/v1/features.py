"""Feature store inspection and invalidation endpoints."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.core.deps import DbSession, RequireAdmin, RequireAnalystPlus
from app.database.redis_client import ping_redis
from app.services.feature_store import get_feature_store
from app.services.feature_store.keys import (
    FEATURE_SCHEMA_VERSION,
    TTL_CUSTOMER_FEATURES,
    TTL_IP_REPUTATION,
    TTL_KNOWN_DEVICES,
    TTL_RECENT_TRANSACTIONS,
    TTL_TRANSACTION_PREDICTION,
)

router = APIRouter()


@router.get("/status")
def feature_store_status(_: RequireAnalystPlus) -> dict:
    return {
        "redis_ok": ping_redis(),
        "schema_version": FEATURE_SCHEMA_VERSION,
        "ttl_seconds": {
            "customer_features": TTL_CUSTOMER_FEATURES,
            "recent_transactions": TTL_RECENT_TRANSACTIONS,
            "known_devices": TTL_KNOWN_DEVICES,
            "ip_reputation": TTL_IP_REPUTATION,
            "transaction_prediction": TTL_TRANSACTION_PREDICTION,
        },
        "note": "PostgreSQL remains authoritative; Redis is cache only.",
    }


@router.get("/customers/{customer_id}")
def get_customer_cached_features(
    customer_id: UUID,
    db: DbSession,
    _: RequireAnalystPlus,
    force_refresh: bool = Query(False),
) -> dict:
    store = get_feature_store()
    features = store.get_customer_features(db, customer_id, force_refresh=force_refresh)
    devices = store.get_known_devices(db, customer_id, force_refresh=force_refresh)
    recent = store.get_recent_transactions(db, customer_id, force_refresh=force_refresh)
    beneficiaries = store.get_beneficiaries(db, customer_id, force_refresh=force_refresh)
    return {
        "customer_id": str(customer_id),
        "features": features,
        "known_devices": devices,
        "recent_transactions": recent,
        "beneficiaries": beneficiaries,
    }


@router.delete("/customers/{customer_id}/cache")
def invalidate_customer_cache(customer_id: UUID, _: RequireAdmin) -> dict:
    deleted = get_feature_store().invalidate_customer(customer_id)
    return {"customer_id": str(customer_id), "keys_deleted": deleted}


@router.get("/predictions/{transaction_id}")
def get_cached_prediction(transaction_id: UUID, _: RequireAnalystPlus) -> dict:
    cached = get_feature_store().get_cached_prediction(transaction_id)
    if cached is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No cached prediction")
    return cached
