import uuid

from sqlmodel import Session, col, func, select

from app.models import Tag, TagCreate, TagPublic, TagsPublic, TagUpdate
from app.services.errors import ConflictError, NotFoundError


def list_tags(
    *, session: Session, owner_id: uuid.UUID, skip: int = 0, limit: int = 100
) -> TagsPublic:
    count_stmt = select(func.count()).select_from(Tag).where(Tag.owner_id == owner_id)
    count = session.exec(count_stmt).one()
    stmt = (
        select(Tag)
        .where(Tag.owner_id == owner_id)
        .order_by(col(Tag.name).asc())
        .offset(skip)
        .limit(limit)
    )
    rows = session.exec(stmt).all()
    return TagsPublic(
        data=[TagPublic.model_validate(row) for row in rows],
        count=count,
    )


def get_tag(*, session: Session, owner_id: uuid.UUID, tag_id: uuid.UUID) -> Tag:
    tag = session.get(Tag, tag_id)
    if not tag or tag.owner_id != owner_id:
        raise NotFoundError("Tag not found")
    return tag


def create_tag(*, session: Session, owner_id: uuid.UUID, data: TagCreate) -> Tag:
    normalized = data.name.strip()
    existing = session.exec(
        select(Tag).where(
            Tag.owner_id == owner_id,
            func.lower(Tag.name) == normalized.lower(),
        )
    ).first()
    if existing:
        raise ConflictError(f"Tag '{normalized}' already exists")

    tag = Tag(name=normalized, color=data.color, owner_id=owner_id)
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return tag


def update_tag(
    *,
    session: Session,
    owner_id: uuid.UUID,
    tag_id: uuid.UUID,
    data: TagUpdate,
) -> Tag:
    tag = get_tag(session=session, owner_id=owner_id, tag_id=tag_id)
    update_dict = data.model_dump(exclude_unset=True)
    if "name" in update_dict and update_dict["name"] is not None:
        normalized = str(update_dict["name"]).strip()
        conflict = session.exec(
            select(Tag).where(
                Tag.owner_id == owner_id,
                func.lower(Tag.name) == normalized.lower(),
                Tag.id != tag_id,
            )
        ).first()
        if conflict:
            raise ConflictError(f"Tag '{normalized}' already exists")
        update_dict["name"] = normalized

    tag.sqlmodel_update(update_dict)
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return tag


def delete_tag(*, session: Session, owner_id: uuid.UUID, tag_id: uuid.UUID) -> None:
    tag = get_tag(session=session, owner_id=owner_id, tag_id=tag_id)
    session.delete(tag)
    session.commit()
