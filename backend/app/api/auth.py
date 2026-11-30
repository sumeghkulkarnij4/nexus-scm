from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from backend.app.database.session import get_db
from backend.app.models.models import AuditLog, Organization, User
from backend.app.schemas.schemas import (
    LoginRequest,
    OrganizationUpdateRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from backend.app.services.audit import log_audit

router = APIRouter(prefix="/auth", tags=["Authentication & Users"])


def _user_to_out(user: User, db: Session) -> UserOut:
    org = db.query(Organization).filter(Organization.id == user.organization_id).first()
    return UserOut(
        id=user.id,
        organization_id=user.organization_id,
        organization_name=org.name if org else "Nexus Retail & Logistics India Pvt Ltd",
        organization_code=org.code if org else "NEXUS-IN",
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        job_title=user.job_title,
        phone=user.phone,
        is_active=user.is_active,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    user.last_login_at = datetime.now(timezone.utc)
    log_audit(db, user.organization_id, user.id, user.email, "USER_LOGIN", "User", str(user.id), "Authenticated via JWT")
    db.commit()

    token = create_access_token({"sub": str(user.id), "role": user.role, "org": user.organization_id})
    return TokenResponse(access_token=token, user=_user_to_out(user, db))


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email is already registered")

    org = db.query(Organization).filter(Organization.code == "NEXUS-IN").first()
    if not org:
        raise HTTPException(status_code=500, detail="Default organization not initialized")

    safe_role = payload.role if payload.role in ("analyst", "viewer", "manager") else "analyst"
    user = User(
        organization_id=org.id,
        email=payload.email.lower(),
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=safe_role,
        job_title=payload.job_title,
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_audit(db, org.id, user.id, user.email, "USER_REGISTERED", "User", str(user.id), f"Role: {safe_role}")
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "role": user.role, "org": user.organization_id})
    return TokenResponse(access_token=token, user=_user_to_out(user, db))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _user_to_out(current_user, db)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name
    if payload.job_title:
        current_user.job_title = payload.job_title
    if payload.phone is not None:
        current_user.phone = payload.phone
    if payload.new_password:
        if not payload.current_password or not verify_password(payload.current_password, current_user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        current_user.hashed_password = hash_password(payload.new_password)

    log_audit(db, current_user.organization_id, current_user.id, current_user.email, "PROFILE_UPDATED", "User", str(current_user.id))
    db.commit()
    db.refresh(current_user)
    return _user_to_out(current_user, db)


@router.get("/organizations")
def list_organizations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orgs = db.query(Organization).order_by(Organization.id.asc()).all()
    return [
        {
            "id": o.id,
            "code": o.code,
            "name": o.name,
            "industry": o.industry,
            "headquarters": o.headquarters,
            "currency": o.currency,
            "service_level_target": o.service_level_target,
            "is_demo": o.is_demo,
            "active": o.id == current_user.organization_id,
        }
        for o in orgs
    ]


@router.put("/organizations/current")
def update_current_organization(
    payload: OrganizationUpdateRequest,
    current_user: User = Depends(require_roles("admin", "manager")),
    db: Session = Depends(get_db),
):
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    if payload.name:
        org.name = payload.name
    if payload.industry:
        org.industry = payload.industry
    if payload.headquarters:
        org.headquarters = payload.headquarters
    if payload.service_level_target is not None:
        org.service_level_target = payload.service_level_target

    log_audit(db, org.id, current_user.id, current_user.email, "ORG_SETTINGS_UPDATED", "Organization", str(org.id))
    db.commit()
    db.refresh(org)
    return {"message": "Organization settings updated", "organization": {"id": org.id, "name": org.name, "service_level_target": org.service_level_target}}


@router.get("/users")
def list_users(current_user: User = Depends(require_roles("admin", "manager")), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.id.asc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "job_title": u.job_title,
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in users
    ]


@router.get("/audit-logs")
def list_audit_logs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.organization_id == current_user.organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(40)
        .all()
    )
    return [
        {
            "id": l.id,
            "actor_email": l.actor_email,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
