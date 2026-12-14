"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1 import (
    audit,
    auth,
    dashboard,
    features,
    investigations,
    ml,
    reports,
    settings,
    system,
    transactions,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(transactions.router, prefix="/transactions", tags=["transactions"])
api_router.include_router(ml.router, prefix="/ml", tags=["ml"])
api_router.include_router(features.router, prefix="/features", tags=["features"])
api_router.include_router(investigations.router, prefix="/investigations", tags=["investigations"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])
