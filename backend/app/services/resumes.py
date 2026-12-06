import uuid
from pathlib import Path
from typing import Any, cast

from sqlalchemy import desc
from sqlalchemy.orm import QueryableAttribute, selectinload
from sqlmodel import Session, col, func, select

from app.models import (
    Resume,
    ResumeDetailPublic,
    ResumePublic,
    ResumesPublic,
    ResumeUpdate,
    ResumeVersion,
    ResumeVersionPublic,
    ResumeVersionSummaryPublic,
    get_datetime_utc,
)
from app.services.errors import NotFoundError
from app.services.extraction import validate_and_extract_resume
from app.services.storage import get_storage_backend


def _to_resume_public(resume: Resume) -> ResumePublic:
    versions_sorted = sorted(
        resume.versions, key=lambda v: v.version_number, reverse=True
    )
    latest = (
        ResumeVersionSummaryPublic.model_validate(versions_sorted[0])
        if versions_sorted
        else None
    )
    return ResumePublic(
        id=resume.id,
        owner_id=resume.owner_id,
        title=resume.title,
        is_primary=resume.is_primary,
        created_at=resume.created_at,
        updated_at=resume.updated_at,
        latest_version=latest,
        version_count=len(versions_sorted),
    )


def _unset_primary_resumes(*, session: Session, owner_id: uuid.UUID) -> None:
    primaries = session.exec(
        select(Resume).where(
            Resume.owner_id == owner_id,
            col(Resume.is_primary).is_(True),
        )
    ).all()
    for item in primaries:
        item.is_primary = False
        session.add(item)


def _rel(attr: object) -> QueryableAttribute[Any]:
    return cast(QueryableAttribute[Any], attr)


def _get_owned_resume(
    *, session: Session, owner_id: uuid.UUID, resume_id: uuid.UUID
) -> Resume:
    stmt = (
        select(Resume)
        .where(Resume.id == resume_id)
        .options(selectinload(_rel(Resume.versions)))
    )
    resume = session.exec(stmt).first()
    if not resume or resume.owner_id != owner_id:
        raise NotFoundError("Resume not found")
    return resume


def list_resumes(
    *, session: Session, owner_id: uuid.UUID, skip: int = 0, limit: int = 100
) -> ResumesPublic:
    count = session.exec(
        select(func.count()).select_from(Resume).where(Resume.owner_id == owner_id)
    ).one()
    stmt = (
        select(Resume)
        .where(Resume.owner_id == owner_id)
        .options(selectinload(_rel(Resume.versions)))
        .order_by(desc(col(Resume.is_primary)), desc(col(Resume.updated_at)))
        .offset(skip)
        .limit(limit)
    )
    rows = session.exec(stmt).all()
    return ResumesPublic(
        data=[_to_resume_public(row) for row in rows],
        count=count,
    )


def get_resume_detail(
    *, session: Session, owner_id: uuid.UUID, resume_id: uuid.UUID
) -> ResumeDetailPublic:
    resume = _get_owned_resume(session=session, owner_id=owner_id, resume_id=resume_id)
    versions = sorted(resume.versions, key=lambda v: v.version_number, reverse=True)
    return ResumeDetailPublic(
        id=resume.id,
        owner_id=resume.owner_id,
        title=resume.title,
        is_primary=resume.is_primary,
        created_at=resume.created_at,
        updated_at=resume.updated_at,
        versions=[ResumeVersionPublic.model_validate(v) for v in versions],
    )


def create_resume_with_upload(
    *,
    session: Session,
    owner_id: uuid.UUID,
    title: str,
    is_primary: bool,
    filename: str,
    content: bytes,
) -> ResumeDetailPublic:
    safe_name = Path(filename).name or "resume.pdf"
    mime_type, extracted_text = validate_and_extract_resume(
        filename=safe_name, content=content
    )

    if is_primary:
        _unset_primary_resumes(session=session, owner_id=owner_id)

    resume = Resume(
        owner_id=owner_id,
        title=title.strip() or Path(safe_name).stem,
        is_primary=is_primary,
    )
    session.add(resume)
    session.flush()

    ext = Path(safe_name).suffix.lower()
    storage_key = f"resumes/{owner_id}/{resume.id}/v1_{uuid.uuid4().hex[:8]}{ext}"
    storage = get_storage_backend()
    saved_key = storage.save(storage_key, content)

    try:
        version = ResumeVersion(
            resume_id=resume.id,
            version_number=1,
            file_name=safe_name,
            file_path=saved_key,
            mime_type=mime_type,
            file_size_bytes=len(content),
            extracted_text=extracted_text,
        )
        session.add(version)
        session.commit()
    except Exception:
        session.rollback()
        storage.delete(saved_key)
        raise

    return get_resume_detail(session=session, owner_id=owner_id, resume_id=resume.id)


def add_resume_version(
    *,
    session: Session,
    owner_id: uuid.UUID,
    resume_id: uuid.UUID,
    filename: str,
    content: bytes,
) -> ResumeDetailPublic:
    resume = _get_owned_resume(session=session, owner_id=owner_id, resume_id=resume_id)
    safe_name = Path(filename).name or "resume.pdf"
    mime_type, extracted_text = validate_and_extract_resume(
        filename=safe_name, content=content
    )

    max_version = max((v.version_number for v in resume.versions), default=0)
    next_version = max_version + 1
    ext = Path(safe_name).suffix.lower()
    storage_key = (
        f"resumes/{owner_id}/{resume.id}/v{next_version}_{uuid.uuid4().hex[:8]}{ext}"
    )

    storage = get_storage_backend()
    saved_key = storage.save(storage_key, content)

    try:
        version = ResumeVersion(
            resume_id=resume.id,
            version_number=next_version,
            file_name=safe_name,
            file_path=saved_key,
            mime_type=mime_type,
            file_size_bytes=len(content),
            extracted_text=extracted_text,
        )
        resume.updated_at = get_datetime_utc()
        session.add(version)
        session.add(resume)
        session.commit()
    except Exception:
        session.rollback()
        storage.delete(saved_key)
        raise

    return get_resume_detail(session=session, owner_id=owner_id, resume_id=resume.id)


def update_resume(
    *,
    session: Session,
    owner_id: uuid.UUID,
    resume_id: uuid.UUID,
    data: ResumeUpdate,
) -> ResumePublic:
    resume = _get_owned_resume(session=session, owner_id=owner_id, resume_id=resume_id)
    update_dict = data.model_dump(exclude_unset=True)
    if update_dict.get("is_primary") is True:
        _unset_primary_resumes(session=session, owner_id=owner_id)
    if "title" in update_dict and update_dict["title"] is not None:
        update_dict["title"] = str(update_dict["title"]).strip()
    update_dict["updated_at"] = get_datetime_utc()
    resume.sqlmodel_update(update_dict)
    session.add(resume)
    session.commit()
    refreshed = _get_owned_resume(
        session=session, owner_id=owner_id, resume_id=resume.id
    )
    return _to_resume_public(refreshed)


def delete_resume(
    *, session: Session, owner_id: uuid.UUID, resume_id: uuid.UUID
) -> None:
    resume = _get_owned_resume(session=session, owner_id=owner_id, resume_id=resume_id)
    file_keys = [version.file_path for version in resume.versions]
    session.delete(resume)
    session.commit()

    storage = get_storage_backend()
    for key in file_keys:
        storage.delete(key)


def get_resume_version_download(
    *,
    session: Session,
    owner_id: uuid.UUID,
    resume_id: uuid.UUID,
    version_id: uuid.UUID,
) -> tuple[str, str, bytes]:
    resume = _get_owned_resume(session=session, owner_id=owner_id, resume_id=resume_id)
    version = next((v for v in resume.versions if v.id == version_id), None)
    if version is None:
        raise NotFoundError("Resume version not found")
    storage = get_storage_backend()
    data = storage.read(version.file_path)
    return version.file_name, version.mime_type, data
