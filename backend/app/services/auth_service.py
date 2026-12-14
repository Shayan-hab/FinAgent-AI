"""Authentication business logic."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token,
    parse_token,
    TokenError,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.services.audit_service import write_audit


class AuthError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not user.is_active:
        raise AuthError("Invalid email or password")
    if not verify_password(password, user.password_hash):
        raise AuthError("Invalid email or password")
    return user


def issue_tokens(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user_id=user.id, role=user.role, email=user.email),
        refresh_token=create_refresh_token(user_id=user.id),
    )


def login(db: Session, email: str, password: str, correlation_id: str | None = None) -> TokenResponse:
    user = authenticate_user(db, email=email, password=password)
    tokens = issue_tokens(user)
    write_audit(
        db,
        actor_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=str(user.id),
        details={"email": user.email},
        correlation_id=correlation_id,
    )
    db.commit()
    return tokens


def refresh_tokens(db: Session, refresh_token: str) -> TokenResponse:
    try:
        payload = parse_token(refresh_token, expected_type="refresh")
    except TokenError as exc:
        raise AuthError(str(exc)) from exc
    from uuid import UUID

    user = db.get(User, UUID(payload["sub"]))
    if user is None or not user.is_active:
        raise AuthError("Invalid refresh token")
    return issue_tokens(user)
