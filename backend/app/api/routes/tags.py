import uuid

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep
from app.models import Message, TagCreate, TagPublic, TagsPublic, TagUpdate
from app.services import tags as tag_service

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("/", response_model=TagsPublic)
def read_tags(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
) -> TagsPublic:
    return tag_service.list_tags(
        session=session, owner_id=current_user.id, skip=skip, limit=limit
    )


@router.post("/", response_model=TagPublic, status_code=201)
def create_tag(
    *, session: SessionDep, current_user: CurrentUser, tag_in: TagCreate
) -> TagPublic:
    tag = tag_service.create_tag(session=session, owner_id=current_user.id, data=tag_in)
    return TagPublic.model_validate(tag)


@router.patch("/{id}", response_model=TagPublic)
def update_tag(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    tag_in: TagUpdate,
) -> TagPublic:
    tag = tag_service.update_tag(
        session=session, owner_id=current_user.id, tag_id=id, data=tag_in
    )
    return TagPublic.model_validate(tag)


@router.delete("/{id}", response_model=Message)
def delete_tag(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    tag_service.delete_tag(session=session, owner_id=current_user.id, tag_id=id)
    return Message(message="Tag deleted successfully")
