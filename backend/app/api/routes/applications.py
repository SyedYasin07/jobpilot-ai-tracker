import uuid
from datetime import datetime

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep
from app.models import (
    ApplicationStatus,
    JobApplicationCreate,
    JobApplicationDetailPublic,
    JobApplicationPublic,
    JobApplicationsPublic,
    JobApplicationStatusUpdate,
    JobApplicationUpdate,
    Message,
    StatusHistoryPublic,
)
from app.services import applications as app_service
from app.services.applications import SortDir, SortField

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("/", response_model=JobApplicationsPublic)
def read_applications(
    session: SessionDep,
    current_user: CurrentUser,
    status: ApplicationStatus | None = None,
    tag_id: uuid.UUID | None = None,
    company_id: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    q: str | None = None,
    sort_by: SortField = "created_at",
    sort_dir: SortDir = "desc",
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
) -> JobApplicationsPublic:
    return app_service.list_applications(
        session=session,
        owner_id=current_user.id,
        status=status,
        tag_id=tag_id,
        company_id=company_id,
        date_from=date_from,
        date_to=date_to,
        q=q,
        sort_by=sort_by,
        sort_dir=sort_dir,
        skip=skip,
        limit=limit,
    )


@router.post("/", response_model=JobApplicationPublic, status_code=201)
def create_application(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    application_in: JobApplicationCreate,
) -> JobApplicationPublic:
    return app_service.create_application(
        session=session, owner_id=current_user.id, data=application_in
    )


@router.get("/{id}", response_model=JobApplicationDetailPublic)
def read_application(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> JobApplicationDetailPublic:
    return app_service.get_application_detail(
        session=session, owner_id=current_user.id, application_id=id
    )


@router.patch("/{id}", response_model=JobApplicationPublic)
def update_application(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    application_in: JobApplicationUpdate,
) -> JobApplicationPublic:
    return app_service.update_application(
        session=session,
        owner_id=current_user.id,
        application_id=id,
        data=application_in,
    )


@router.patch("/{id}/status", response_model=JobApplicationPublic)
def move_application_status(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    status_in: JobApplicationStatusUpdate,
) -> JobApplicationPublic:
    return app_service.move_application_status(
        session=session,
        owner_id=current_user.id,
        application_id=id,
        data=status_in,
    )


@router.delete("/{id}", response_model=Message)
def delete_application(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    app_service.delete_application(
        session=session, owner_id=current_user.id, application_id=id
    )
    return Message(message="Application deleted successfully")


@router.get("/{id}/history", response_model=list[StatusHistoryPublic])
def read_application_history(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> list[StatusHistoryPublic]:
    return app_service.list_application_history(
        session=session, owner_id=current_user.id, application_id=id
    )
