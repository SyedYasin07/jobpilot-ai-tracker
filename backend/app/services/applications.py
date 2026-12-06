import uuid
from datetime import datetime
from typing import Any, Literal, cast

from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import QueryableAttribute, selectinload
from sqlmodel import Session, col, func, select

from app.models import (
    ApplicationStatus,
    Company,
    JobApplication,
    JobApplicationCreate,
    JobApplicationDetailPublic,
    JobApplicationPublic,
    JobApplicationsPublic,
    JobApplicationStatusUpdate,
    JobApplicationTag,
    JobApplicationUpdate,
    StatusHistory,
    StatusHistoryPublic,
    Tag,
    get_datetime_utc,
)
from app.services import companies as company_service
from app.services.errors import NotFoundError, ValidationError

SortField = Literal[
    "created_at",
    "updated_at",
    "applied_at",
    "deadline",
    "title",
    "salary_max",
    "position",
]
SortDir = Literal["asc", "desc"]

_SORT_COLUMNS = {
    "created_at": JobApplication.created_at,
    "updated_at": JobApplication.updated_at,
    "applied_at": JobApplication.applied_at,
    "deadline": JobApplication.deadline,
    "title": JobApplication.title,
    "salary_max": JobApplication.salary_max,
    "position": JobApplication.position,
}


def _rel(attr: object) -> QueryableAttribute[Any]:
    return cast(QueryableAttribute[Any], attr)


def _resolve_company_id(
    *,
    session: Session,
    owner_id: uuid.UUID,
    company_id: uuid.UUID | None,
    company_name: str | None,
) -> uuid.UUID:
    if company_id is not None:
        company = company_service.get_company(
            session=session, owner_id=owner_id, company_id=company_id
        )
        return company.id
    if company_name and company_name.strip():
        company = company_service.get_or_create_company_by_name(
            session=session, owner_id=owner_id, name=company_name
        )
        return company.id
    raise ValidationError("Either company_id or company_name must be provided")


def _resolve_tags(
    *, session: Session, owner_id: uuid.UUID, tag_ids: list[uuid.UUID]
) -> list[Tag]:
    if not tag_ids:
        return []
    unique_ids = list(dict.fromkeys(tag_ids))
    tags = list(
        session.exec(
            select(Tag).where(Tag.owner_id == owner_id, col(Tag.id).in_(unique_ids))
        ).all()
    )
    if len(tags) != len(unique_ids):
        raise NotFoundError("One or more tags were not found")
    return tags


def _next_column_position(
    *, session: Session, owner_id: uuid.UUID, status: ApplicationStatus
) -> int:
    max_pos = session.exec(
        select(func.max(JobApplication.position)).where(
            JobApplication.owner_id == owner_id,
            JobApplication.status == status,
        )
    ).one()
    return 0 if max_pos is None else int(max_pos) + 1


def _get_owned_application(
    *,
    session: Session,
    owner_id: uuid.UUID,
    application_id: uuid.UUID,
    include_details: bool = False,
) -> JobApplication:
    options = [
        selectinload(_rel(JobApplication.company)),
        selectinload(_rel(JobApplication.tags)),
    ]
    if include_details:
        options.extend(
            [
                selectinload(_rel(JobApplication.status_history)),
                selectinload(_rel(JobApplication.reminders)),
            ]
        )

    stmt = (
        select(JobApplication)
        .where(JobApplication.id == application_id)
        .options(*options)
    )
    app_obj = session.exec(stmt).first()
    if not app_obj or app_obj.owner_id != owner_id:
        raise NotFoundError("Job application not found")
    return app_obj


def _apply_application_filters(
    stmt: Any,
    *,
    owner_id: uuid.UUID,
    status: ApplicationStatus | None,
    tag_id: uuid.UUID | None,
    company_id: uuid.UUID | None,
    date_from: datetime | None,
    date_to: datetime | None,
    q: str | None,
) -> Any:
    stmt = stmt.where(JobApplication.owner_id == owner_id)
    if status is not None:
        stmt = stmt.where(JobApplication.status == status)
    if company_id is not None:
        stmt = stmt.where(JobApplication.company_id == company_id)
    if date_from is not None:
        stmt = stmt.where(JobApplication.created_at >= date_from)
    if date_to is not None:
        stmt = stmt.where(JobApplication.created_at <= date_to)
    if tag_id is not None:
        tag_subquery = select(JobApplicationTag.application_id).where(
            JobApplicationTag.tag_id == tag_id
        )
        stmt = stmt.where(col(JobApplication.id).in_(tag_subquery))
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.join(
            Company, col(JobApplication.company_id) == col(Company.id)
        ).where(
            or_(
                col(JobApplication.title).ilike(pattern),
                col(JobApplication.location).ilike(pattern),
                col(JobApplication.notes).ilike(pattern),
                col(Company.name).ilike(pattern),
            )
        )
    return stmt


def list_applications(
    *,
    session: Session,
    owner_id: uuid.UUID,
    status: ApplicationStatus | None = None,
    tag_id: uuid.UUID | None = None,
    company_id: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    q: str | None = None,
    sort_by: SortField = "created_at",
    sort_dir: SortDir = "desc",
    skip: int = 0,
    limit: int = 100,
) -> JobApplicationsPublic:
    count_stmt = _apply_application_filters(
        select(func.count()).select_from(JobApplication),
        owner_id=owner_id,
        status=status,
        tag_id=tag_id,
        company_id=company_id,
        date_from=date_from,
        date_to=date_to,
        q=q,
    )
    count = int(session.exec(count_stmt).one())

    order_column = col(_SORT_COLUMNS[sort_by])
    order_expr = asc(order_column) if sort_dir == "asc" else desc(order_column)

    stmt = (
        _apply_application_filters(
            select(JobApplication),
            owner_id=owner_id,
            status=status,
            tag_id=tag_id,
            company_id=company_id,
            date_from=date_from,
            date_to=date_to,
            q=q,
        )
        .options(
            selectinload(_rel(JobApplication.company)),
            selectinload(_rel(JobApplication.tags)),
        )
        .order_by(order_expr, asc(col(JobApplication.position)))
        .offset(skip)
        .limit(limit)
    )
    rows = session.exec(stmt).all()
    return JobApplicationsPublic(
        data=[JobApplicationPublic.model_validate(row) for row in rows],
        count=count,
    )


def get_application_detail(
    *, session: Session, owner_id: uuid.UUID, application_id: uuid.UUID
) -> JobApplicationDetailPublic:
    app_obj = _get_owned_application(
        session=session,
        owner_id=owner_id,
        application_id=application_id,
        include_details=True,
    )
    detail = JobApplicationDetailPublic.model_validate(app_obj)
    detail.status_history.sort(key=lambda item: item.changed_at, reverse=True)
    detail.reminders.sort(key=lambda item: item.remind_at)
    return detail


def create_application(
    *, session: Session, owner_id: uuid.UUID, data: JobApplicationCreate
) -> JobApplicationPublic:
    company_id = _resolve_company_id(
        session=session,
        owner_id=owner_id,
        company_id=data.company_id,
        company_name=data.company_name,
    )
    tags = _resolve_tags(session=session, owner_id=owner_id, tag_ids=data.tag_ids)

    position = data.position
    if position == 0:
        position = _next_column_position(
            session=session, owner_id=owner_id, status=data.status
        )

    applied_at = data.applied_at
    if data.status == ApplicationStatus.APPLIED and applied_at is None:
        applied_at = get_datetime_utc()

    payload = data.model_dump(exclude={"company_id", "company_name", "tag_ids"})
    payload["applied_at"] = applied_at
    payload["position"] = position

    app_obj = JobApplication(
        **payload,
        owner_id=owner_id,
        company_id=company_id,
    )
    app_obj.tags = tags
    session.add(app_obj)
    session.flush()

    history = StatusHistory(
        application_id=app_obj.id,
        changed_by_id=owner_id,
        from_status=None,
        to_status=app_obj.status,
        note="Application created",
    )
    session.add(history)
    session.commit()

    refreshed = _get_owned_application(
        session=session, owner_id=owner_id, application_id=app_obj.id
    )
    return JobApplicationPublic.model_validate(refreshed)


def update_application(
    *,
    session: Session,
    owner_id: uuid.UUID,
    application_id: uuid.UUID,
    data: JobApplicationUpdate,
) -> JobApplicationPublic:
    app_obj = _get_owned_application(
        session=session, owner_id=owner_id, application_id=application_id
    )
    old_status = app_obj.status
    update_dict = data.model_dump(
        exclude_unset=True,
        exclude={"company_id", "company_name", "tag_ids", "status_note"},
    )

    new_min = update_dict.get("salary_min", app_obj.salary_min)
    new_max = update_dict.get("salary_max", app_obj.salary_max)
    if new_min is not None and new_max is not None and new_max < new_min:
        raise ValidationError("salary_max must be greater than or equal to salary_min")

    if data.company_id is not None or (
        data.company_name is not None and data.company_name.strip()
    ):
        app_obj.company_id = _resolve_company_id(
            session=session,
            owner_id=owner_id,
            company_id=data.company_id,
            company_name=data.company_name,
        )

    if data.tag_ids is not None:
        app_obj.tags = _resolve_tags(
            session=session, owner_id=owner_id, tag_ids=data.tag_ids
        )

    new_status = update_dict.get("status")
    if (
        new_status == ApplicationStatus.APPLIED
        and app_obj.applied_at is None
        and update_dict.get("applied_at") is None
    ):
        update_dict["applied_at"] = get_datetime_utc()

    update_dict["updated_at"] = get_datetime_utc()
    app_obj.sqlmodel_update(update_dict)
    session.add(app_obj)

    if new_status is not None and new_status != old_status:
        session.add(
            StatusHistory(
                application_id=app_obj.id,
                changed_by_id=owner_id,
                from_status=old_status,
                to_status=new_status,
                note=data.status_note,
            )
        )

    session.commit()
    refreshed = _get_owned_application(
        session=session, owner_id=owner_id, application_id=app_obj.id
    )
    return JobApplicationPublic.model_validate(refreshed)


def move_application_status(
    *,
    session: Session,
    owner_id: uuid.UUID,
    application_id: uuid.UUID,
    data: JobApplicationStatusUpdate,
) -> JobApplicationPublic:
    app_obj = _get_owned_application(
        session=session, owner_id=owner_id, application_id=application_id
    )
    old_status = app_obj.status
    now = get_datetime_utc()

    app_obj.status = data.status
    app_obj.position = data.position
    app_obj.updated_at = now
    if data.status == ApplicationStatus.APPLIED and app_obj.applied_at is None:
        app_obj.applied_at = now

    session.add(app_obj)
    if data.status != old_status:
        session.add(
            StatusHistory(
                application_id=app_obj.id,
                changed_by_id=owner_id,
                from_status=old_status,
                to_status=data.status,
                note=data.note,
            )
        )

    session.commit()
    refreshed = _get_owned_application(
        session=session, owner_id=owner_id, application_id=app_obj.id
    )
    return JobApplicationPublic.model_validate(refreshed)


def delete_application(
    *, session: Session, owner_id: uuid.UUID, application_id: uuid.UUID
) -> None:
    app_obj = _get_owned_application(
        session=session, owner_id=owner_id, application_id=application_id
    )
    session.delete(app_obj)
    session.commit()


def list_application_history(
    *, session: Session, owner_id: uuid.UUID, application_id: uuid.UUID
) -> list[StatusHistoryPublic]:
    _get_owned_application(
        session=session, owner_id=owner_id, application_id=application_id
    )
    rows = session.exec(
        select(StatusHistory)
        .where(StatusHistory.application_id == application_id)
        .order_by(desc(col(StatusHistory.changed_at)))
    ).all()
    return [StatusHistoryPublic.model_validate(row) for row in rows]
