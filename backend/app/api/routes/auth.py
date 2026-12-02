import smtplib
from datetime import UTC, datetime
from email.message import EmailMessage

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_user, oauth2_scheme
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.models.knowledge import KnowledgeEntry
from app.models.organization import Organization, TeamMembership
from app.models.project import Project
from app.models.reproduction import ReproductionJob
from app.models.revoked_token import RevokedToken
from app.models.session import DebugSession
from app.models.user import User
from app.schemas.auth import (
    AccountDeleteRequest,
    LoginRequest,
    LogoutRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("15/minute")
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(name=payload.name, email=str(payload.email).lower(), password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("20/minute")
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = jwt.decode(payload.refresh_token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        if claims.get("type") != "refresh":
            raise JWTError("Not a refresh token")
        if claims.get("jti") and db.get(RevokedToken, claims["jti"]):
            raise JWTError("Refresh token has been revoked")
        user = db.get(User, claims["sub"])
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc
    if not user:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    revoke_token_claims(claims, user.id, db)
    db.commit()
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/logout")
def logout(
    payload: LogoutRequest,
    token: str = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    access_claims = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    revoke_token_claims(access_claims, current_user.id, db)
    refresh_revoked = False
    if payload.refresh_token:
        try:
            refresh_claims = jwt.decode(
                payload.refresh_token,
                settings.jwt_secret_key,
                algorithms=[settings.jwt_algorithm],
            )
            if refresh_claims.get("type") == "refresh" and refresh_claims.get("sub") == current_user.id:
                revoke_token_claims(refresh_claims, current_user.id, db)
                refresh_revoked = True
        except JWTError:
            refresh_revoked = False
    db.commit()
    return {"logged_out": True, "refresh_revoked": refresh_revoked}


def revoke_token_claims(claims: dict, user_id: str, db: Session) -> None:
    token_id = claims.get("jti")
    expires = claims.get("exp")
    if not token_id or not expires or db.get(RevokedToken, token_id):
        return
    db.add(
        RevokedToken(
            token_id=token_id,
            user_id=user_id,
            expires_at=datetime.fromtimestamp(expires, tz=UTC),
        )
    )


@router.post("/password-reset/request")
@limiter.limit("3/hour")
def password_reset_request(
    request: Request,
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if not user:
        return {"message": "If the account exists, a reset link will be sent"}
    token = create_password_reset_token(user.id)
    if settings.smtp_host and settings.smtp_from_email:
        message = EmailMessage()
        message["Subject"] = "Reset your DevReplay AI password"
        message["From"] = settings.smtp_from_email
        message["To"] = user.email
        message.set_content(
            "Use this one-time token to reset your DevReplay AI password:\n\n"
            f"{token}\n\nIt expires in 30 minutes. If you did not request this, ignore this email."
        )
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
                smtp.starttls()
                if settings.smtp_username and settings.smtp_password:
                    smtp.login(settings.smtp_username, settings.smtp_password)
                smtp.send_message(message)
        except OSError as exc:
            raise HTTPException(status_code=503, detail="Password reset email could not be sent") from exc
        return {"message": "If the account exists, a reset link will be sent"}
    if settings.app_env.lower() == "development":
        return {
            "message": "Development mode: use this reset token; it expires in 30 minutes.",
            "reset_token": token,
        }
    raise HTTPException(status_code=503, detail="Password reset email is not configured")


@router.post("/password-reset/confirm")
def password_reset_confirm(
    payload: PasswordResetConfirm,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    try:
        claims = jwt.decode(payload.token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        if claims.get("type") != "password_reset":
            raise JWTError("Not a password reset token")
        if claims.get("jti") and db.get(RevokedToken, claims["jti"]):
            raise JWTError("Reset token has already been used")
        user = db.get(User, claims["sub"])
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired reset token") from exc
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired reset token")
    user.password_hash = hash_password(payload.new_password)
    revoke_token_claims(claims, user.id, db)
    db.commit()
    return {"message": "Password reset successfully"}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return UserResponse(id=current_user.id, name=current_user.name, email=current_user.email)


@router.get("/export")
def export_user_data(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = db.scalars(select(DebugSession).where(DebugSession.owner_id == current_user.id)).all()
    projects = db.scalars(select(Project).where(Project.owner_id == current_user.id)).all()
    knowledge = db.scalars(
        select(KnowledgeEntry).where(KnowledgeEntry.author_id == current_user.id)
    ).all()
    memberships = db.scalars(
        select(TeamMembership).where(TeamMembership.user_id == current_user.id)
    ).all()
    return {
        "user": {"id": current_user.id, "name": current_user.name, "email": current_user.email},
        "debug_sessions": [
            {"id": item.id, "title": item.title, "project_name": item.project_name,
             "language": item.language, "error_text": item.error_text, "stack_trace": item.stack_trace,
             "status": item.status, "created_at": item.created_at.isoformat()}
            for item in sessions
        ],
        "projects": [{"id": item.id, "name": item.name, "language": item.language} for item in projects],
        "knowledge_entries": [
            {"id": item.id, "title": item.title, "original_error": item.original_error,
             "root_cause": item.root_cause, "solution": item.solution, "verified": item.verified}
            for item in knowledge
        ],
        "organizations": [
            {"id": item.organization_id, "role": item.role}
            for item in memberships
        ],
    }


@router.delete("/me", status_code=204)
def delete_account(
    payload: AccountDeleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    if not verify_password(payload.password, current_user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid password")

    owned_sessions = db.scalars(
        select(DebugSession).where(DebugSession.owner_id == current_user.id)
    ).all()
    for session in owned_sessions:
        db.query(ReproductionJob).filter(ReproductionJob.session_id == session.id).delete()
        db.delete(session)

    db.query(Project).filter(Project.owner_id == current_user.id).delete()
    db.query(KnowledgeEntry).filter(KnowledgeEntry.author_id == current_user.id).delete()
    db.query(RevokedToken).filter(RevokedToken.user_id == current_user.id).delete()

    memberships = db.scalars(
        select(TeamMembership).where(TeamMembership.user_id == current_user.id)
    ).all()
    for membership in memberships:
        if membership.role == "owner":
            remaining = db.scalars(
                select(TeamMembership)
                .where(
                    TeamMembership.organization_id == membership.organization_id,
                    TeamMembership.user_id != current_user.id,
                )
                .order_by(TeamMembership.created_at)
            ).first()
            if remaining:
                remaining.role = "owner"
            else:
                db.query(DebugSession).filter(
                    DebugSession.organization_id == membership.organization_id
                ).update({"organization_id": None})
                organization = db.get(Organization, membership.organization_id)
                db.query(TeamMembership).filter(
                    TeamMembership.organization_id == membership.organization_id
                ).delete()
                if organization:
                    db.delete(organization)
                continue
        db.delete(membership)

    db.delete(current_user)
    db.commit()
    return Response(status_code=204)
