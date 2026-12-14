"""Authentication endpoints."""

from fastapi import APIRouter, Header, HTTPException, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse, UserOut
from app.services.auth_service import AuthError, login, refresh_tokens

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login_endpoint(
    body: LoginRequest,
    db: DbSession,
    x_correlation_id: str | None = Header(default=None, alias="X-Correlation-ID"),
) -> TokenResponse:
    try:
        return login(db, email=body.email.lower(), password=body.password, correlation_id=x_correlation_id)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from exc


@router.post("/refresh", response_model=TokenResponse)
def refresh_endpoint(body: RefreshRequest, db: DbSession) -> TokenResponse:
    try:
        return refresh_tokens(db, body.refresh_token)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from exc


@router.get("/me", response_model=UserOut)
def me_endpoint(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
