import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import Response

from app.api.deps import CurrentUser, SessionDep
from app.models import (
    Message,
    ResumeDetailPublic,
    ResumePublic,
    ResumesPublic,
    ResumeUpdate,
)
from app.services import resumes as resume_service

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.get("/", response_model=ResumesPublic)
def read_resumes(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
) -> ResumesPublic:
    return resume_service.list_resumes(
        session=session, owner_id=current_user.id, skip=skip, limit=limit
    )


@router.post("/", response_model=ResumeDetailPublic, status_code=201)
async def upload_resume(
    session: SessionDep,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    title: Annotated[str, Form()] = "",
    is_primary: Annotated[bool, Form()] = False,
) -> ResumeDetailPublic:
    content = await file.read()
    return resume_service.create_resume_with_upload(
        session=session,
        owner_id=current_user.id,
        title=title,
        is_primary=is_primary,
        filename=file.filename or "resume.pdf",
        content=content,
    )


@router.get("/{id}", response_model=ResumeDetailPublic)
def read_resume(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> ResumeDetailPublic:
    return resume_service.get_resume_detail(
        session=session, owner_id=current_user.id, resume_id=id
    )


@router.post("/{id}/versions", response_model=ResumeDetailPublic, status_code=201)
async def upload_resume_version(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    file: UploadFile = File(...),
) -> ResumeDetailPublic:
    content = await file.read()
    return resume_service.add_resume_version(
        session=session,
        owner_id=current_user.id,
        resume_id=id,
        filename=file.filename or "resume.pdf",
        content=content,
    )


@router.get("/{id}/versions/{version_id}/download")
def download_resume_version(
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    version_id: uuid.UUID,
) -> Response:
    filename, mime_type, data = resume_service.get_resume_version_download(
        session=session,
        owner_id=current_user.id,
        resume_id=id,
        version_id=version_id,
    )
    safe_filename = filename.replace('"', "")
    return Response(
        content=data,
        media_type=mime_type,
        headers={"Content-Disposition": f'attachment; filename="{safe_filename}"'},
    )


@router.patch("/{id}", response_model=ResumePublic)
def update_resume(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    resume_in: ResumeUpdate,
) -> ResumePublic:
    return resume_service.update_resume(
        session=session, owner_id=current_user.id, resume_id=id, data=resume_in
    )


@router.delete("/{id}", response_model=Message)
def delete_resume(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    resume_service.delete_resume(
        session=session, owner_id=current_user.id, resume_id=id
    )
    return Message(message="Resume deleted successfully")
