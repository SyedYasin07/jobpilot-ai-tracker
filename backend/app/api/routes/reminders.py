import uuid

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep
from app.models import (
    Message,
    ReminderCreate,
    ReminderPublic,
    RemindersPublic,
    ReminderUpdate,
)
from app.services import reminders as reminder_service

router = APIRouter(prefix="/reminders", tags=["reminders"])


@router.get("/", response_model=RemindersPublic)
def read_reminders(
    session: SessionDep,
    current_user: CurrentUser,
    application_id: uuid.UUID | None = None,
    upcoming_only: bool = False,
    include_dismissed: bool = True,
    is_sent: bool | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
) -> RemindersPublic:
    return reminder_service.list_reminders(
        session=session,
        owner_id=current_user.id,
        application_id=application_id,
        upcoming_only=upcoming_only,
        include_dismissed=include_dismissed,
        is_sent=is_sent,
        skip=skip,
        limit=limit,
    )


@router.post("/", response_model=ReminderPublic, status_code=201)
def create_reminder(
    *, session: SessionDep, current_user: CurrentUser, reminder_in: ReminderCreate
) -> ReminderPublic:
    reminder = reminder_service.create_reminder(
        session=session, owner_id=current_user.id, data=reminder_in
    )
    return ReminderPublic.model_validate(reminder)


@router.patch("/{id}", response_model=ReminderPublic)
def update_reminder(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    reminder_in: ReminderUpdate,
) -> ReminderPublic:
    reminder = reminder_service.update_reminder(
        session=session, owner_id=current_user.id, reminder_id=id, data=reminder_in
    )
    return ReminderPublic.model_validate(reminder)


@router.delete("/{id}", response_model=Message)
def delete_reminder(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    reminder_service.delete_reminder(
        session=session, owner_id=current_user.id, reminder_id=id
    )
    return Message(message="Reminder deleted successfully")
