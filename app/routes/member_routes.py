from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.member_schema import MemberCreate, MemberUpdate
from app.services.member_service import (
    create_member,
    get_member,
    get_members,
    update_member,
)
from app.services.auth_dependencies import require_librarian_or_admin

router = APIRouter(prefix="/members", tags=["Members"])


@router.post("/", status_code=201)
def add_member(
    member: MemberCreate,
    staff=Depends(require_librarian_or_admin)
):
    try:
        return create_member(member, staff)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.get("/")
def list_members(
    q: str | None = Query(default=None, max_length=120),
    status: str | None = Query(default=None, pattern="^(active|inactive)$"),
    staff=Depends(require_librarian_or_admin)
):
    return get_members(q, status)


@router.get("/{member_id}")
def member_details(
    member_id: str,
    staff=Depends(require_librarian_or_admin)
):
    member = get_member(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@router.patch("/{member_id}")
def edit_member(
    member_id: str,
    member_update: MemberUpdate,
    staff=Depends(require_librarian_or_admin)
):
    try:
        return update_member(
            member_id,
            member_update.model_dump(exclude_unset=True),
            staff
        )
    except ValueError as error:
        raise HTTPException(status_code=404 if str(error) == "Member not found" else 400, detail=str(error))
