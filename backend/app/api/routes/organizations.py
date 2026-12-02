import re
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.organization import Organization, TeamMembership
from app.models.user import User

router = APIRouter(prefix="/organizations", tags=["Organizations"])


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)


class MembershipCreate(BaseModel):
    email: EmailStr
    role: str = Field(default="member", pattern="^(member|admin)$")


def membership_for(db: Session, organization_id: str, user_id: str) -> TeamMembership | None:
    return db.scalar(
        select(TeamMembership).where(
            TeamMembership.organization_id == organization_id,
            TeamMembership.user_id == user_id,
        )
    )


@router.get("")
def list_organizations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    memberships = db.scalars(select(TeamMembership).where(TeamMembership.user_id == user.id)).all()
    items = []
    for membership in memberships:
        organization = db.get(Organization, membership.organization_id)
        if organization:
            items.append(
                {"id": organization.id, "name": organization.name, "slug": organization.slug,
                 "role": membership.role}
            )
    return items


@router.post("", status_code=201)
def create_organization(
    payload: OrganizationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    base_slug = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-") or "team"
    organization = Organization(
        name=payload.name,
        slug=f"{base_slug}-{uuid4().hex[:8]}",
    )
    db.add(organization)
    db.flush()
    db.add(TeamMembership(organization_id=organization.id, user_id=user.id, role="owner"))
    db.commit()
    return {"id": organization.id, "name": organization.name, "slug": organization.slug}


@router.get("/{organization_id}/members")
def list_members(
    organization_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not membership_for(db, organization_id, user.id):
        raise HTTPException(status_code=404, detail="Organization not found")
    memberships = db.scalars(
        select(TeamMembership).where(TeamMembership.organization_id == organization_id)
    ).all()
    return [
        {"user_id": member.user_id, "name": db.get(User, member.user_id).name,
         "email": db.get(User, member.user_id).email, "role": member.role}
        for member in memberships
        if db.get(User, member.user_id)
    ]


@router.post("/{organization_id}/members", status_code=201)
def add_member(
    organization_id: str,
    payload: MembershipCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    current_membership = membership_for(db, organization_id, user.id)
    if not current_membership or current_membership.role not in {"owner", "admin"}:
        raise HTTPException(status_code=404, detail="Organization not found")
    new_user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if not new_user:
        raise HTTPException(status_code=404, detail="User must register before joining a team")
    existing = membership_for(db, organization_id, new_user.id)
    if existing:
        existing.role = payload.role
    else:
        db.add(
            TeamMembership(
                organization_id=organization_id,
                user_id=new_user.id,
                role=payload.role,
            )
        )
    db.commit()
    return {"user_id": new_user.id, "email": new_user.email, "role": payload.role}
