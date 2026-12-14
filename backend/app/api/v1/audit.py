"""Audit log listing."""

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.core.deps import DbSession, RequireAdmin
from app.models.audit import AuditLog

router = APIRouter()


@router.get("")
def list_audit_logs(
    db: DbSession,
    _: RequireAdmin,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    action: str | None = None,
) -> dict:
    query = select(AuditLog)
    count_query = select(func.count()).select_from(AuditLog)
    if action:
        query = query.where(AuditLog.action == action)
        count_query = count_query.where(AuditLog.action == action)
    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(AuditLog.timestamp.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "items": [
            {
                "id": row.id,
                "actor_id": str(row.actor_id) if row.actor_id else None,
                "action": row.action,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "details": row.details,
                "correlation_id": row.correlation_id,
                "timestamp": row.timestamp.isoformat(),
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
