import uuid
from typing import Any

from sqlalchemy import asc
from sqlmodel import Session, col, func, select

from app.models import (
    JobApplication,
    Reminder,
    ReminderCreate,
    ReminderPublic,
    RemindersPublic,
    ReminderUpdate,
    get_datetime_utc,
)
from app.services.errors import NotFoundError


def _apply_reminder_filters(
    stmt: Any,
    *,
    owner_id: uuid.UUID,
    application_id: uuid.UUID | None,
    upcoming_only: bool,
    include_dismissed: bool,
    is_sent: bool | None,
) -> Any:
    stmt = stmt.where(Reminder.owner_id == owner_id)
    if application_id is not None:
        stmt = stmt.where(Reminder.application_id == application_id)
    if upcoming_only:
        stmt = stmt.where(Reminder.remind_at >= get_datetime_utc())
    if not include_dismissed:
        stmt = stmt.where(col(Reminder.is_dismissed).is_(False))
    if is_sent is not None:
        stmt = stmt.where(col(Reminder.is_sent).is_(is_sent))
    return stmt


def list_reminders(
    *,
    session: Session,
    owner_id: uuid.UUID,
    application_id: uuid.UUID | None = None,
    upcoming_only: bool = False,
    include_dismissed: bool = True,
    is_sent: bool | None = None,
    skip: int = 0,
    limit: int = 100,
) -> RemindersPublic:
    count_stmt = _apply_reminder_filters(
        select(func.count()).select_from(Reminder),
        owner_id=owner_id,
        application_id=application_id,
        upcoming_only=upcoming_only,
        include_dismissed=include_dismissed,
        is_sent=is_sent,
    )
    count = int(session.exec(count_stmt).one())

    stmt = (
        _apply_reminder_filters(
            select(Reminder),
            owner_id=owner_id,
            application_id=application_id,
            upcoming_only=upcoming_only,
            include_dismissed=include_dismissed,
            is_sent=is_sent,
        )
        .order_by(asc(col(Reminder.remind_at)))
        .offset(skip)
        .limit(limit)
    )
    rows = session.exec(stmt).all()
    return RemindersPublic(
        data=[ReminderPublic.model_validate(row) for row in rows],
        count=count,
    )


def get_reminder(
    *, session: Session, owner_id: uuid.UUID, reminder_id: uuid.UUID
) -> Reminder:
    reminder = session.get(Reminder, reminder_id)
    if not reminder or reminder.owner_id != owner_id:
        raise NotFoundError("Reminder not found")
    return reminder


def create_reminder(
    *, session: Session, owner_id: uuid.UUID, data: ReminderCreate
) -> Reminder:
    application = session.get(JobApplication, data.application_id)
    if not application or application.owner_id != owner_id:
        raise NotFoundError("Job application not found")

    reminder = Reminder.model_validate(data, update={"owner_id": owner_id})
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    return reminder


def update_reminder(
    *,
    session: Session,
    owner_id: uuid.UUID,
    reminder_id: uuid.UUID,
    data: ReminderUpdate,
) -> Reminder:
    reminder = get_reminder(session=session, owner_id=owner_id, reminder_id=reminder_id)
    update_dict = data.model_dump(exclude_unset=True)
    reminder.sqlmodel_update(update_dict)
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    return reminder


def delete_reminder(
    *, session: Session, owner_id: uuid.UUID, reminder_id: uuid.UUID
) -> None:
    reminder = get_reminder(session=session, owner_id=owner_id, reminder_id=reminder_id)
    session.delete(reminder)
    session.commit()
