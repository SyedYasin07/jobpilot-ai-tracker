import uuid
from datetime import datetime
from enum import StrEnum
from typing import Self

from pydantic import field_validator, model_validator
from sqlalchemy import DateTime, Index, Text, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlmodel import Field, Relationship, SQLModel

from app.models.common import get_datetime_utc
from app.models.user import User


class ApplicationStatus(StrEnum):
    WISHLIST = "wishlist"
    APPLIED = "applied"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"


class ReminderType(StrEnum):
    FOLLOW_UP = "follow_up"
    DEADLINE = "deadline"
    CUSTOM = "custom"


class JobApplicationTag(SQLModel, table=True):
    __tablename__ = "job_application_tag"

    application_id: uuid.UUID = Field(
        foreign_key="job_application.id", primary_key=True, ondelete="CASCADE"
    )
    tag_id: uuid.UUID = Field(
        foreign_key="tag.id", primary_key=True, ondelete="CASCADE"
    )


class CompanyBase(SQLModel):
    name: str = Field(min_length=1, max_length=255)
    website: str | None = Field(default=None, max_length=500)
    industry: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, sa_type=Text)


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    website: str | None = Field(default=None, max_length=500)
    industry: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None)


class Company(CompanyBase, table=True):
    __table_args__ = (Index("ix_company_owner_name", "owner_id", "name"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE", index=True
    )
    created_at: datetime = Field(
        default_factory=get_datetime_utc, sa_type=DateTime(timezone=True)
    )
    updated_at: datetime = Field(
        default_factory=get_datetime_utc, sa_type=DateTime(timezone=True)
    )
    owner: User | None = Relationship(back_populates="companies")
    applications: list[JobApplication] = Relationship(
        back_populates="company", cascade_delete=True
    )


class CompanyPublic(CompanyBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class CompaniesPublic(SQLModel):
    data: list[CompanyPublic]
    count: int


class TagBase(SQLModel):
    name: str = Field(min_length=1, max_length=64)
    color: str = Field(default="#6366f1", max_length=32)


class TagCreate(TagBase):
    pass


class TagUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    color: str | None = Field(default=None, max_length=32)


class Tag(TagBase, table=True):
    __table_args__ = (UniqueConstraint("owner_id", "name", name="uq_tag_owner_name"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE", index=True
    )
    created_at: datetime = Field(
        default_factory=get_datetime_utc, sa_type=DateTime(timezone=True)
    )
    owner: User | None = Relationship(back_populates="tags")
    applications: list[JobApplication] = Relationship(
        back_populates="tags", link_model=JobApplicationTag
    )


class TagPublic(TagBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime


class TagsPublic(SQLModel):
    data: list[TagPublic]
    count: int


class JobApplicationBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    url: str | None = Field(default=None, max_length=1000)
    location: str | None = Field(default=None, max_length=255)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    salary_currency: str = Field(default="USD", max_length=10)
    status: ApplicationStatus = Field(
        default=ApplicationStatus.WISHLIST,
        sa_type=SAEnum(
            ApplicationStatus,
            native_enum=False,
            length=32,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
    )
    position: int = Field(default=0, ge=0)
    job_description: str | None = Field(default=None, sa_type=Text)
    notes: str | None = Field(default=None, sa_type=Text)
    applied_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    deadline: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))

    @field_validator("title")
    @classmethod
    def _validate_non_blank_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Title must not be blank")
        return stripped

    @model_validator(mode="after")
    def _validate_salary_range(self) -> Self:
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValueError("salary_max must be greater than or equal to salary_min")
        return self


class JobApplicationCreate(JobApplicationBase):
    company_id: uuid.UUID | None = None
    company_name: str | None = Field(default=None, min_length=1, max_length=255)
    tag_ids: list[uuid.UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_company_ref(self) -> Self:
        if self.company_id is None and (
            self.company_name is None or not self.company_name.strip()
        ):
            raise ValueError("Either company_id or company_name must be provided")
        return self


class JobApplicationUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    company_id: uuid.UUID | None = None
    company_name: str | None = Field(default=None, min_length=1, max_length=255)
    url: str | None = Field(default=None, max_length=1000)
    location: str | None = Field(default=None, max_length=255)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, max_length=10)
    status: ApplicationStatus | None = None
    position: int | None = Field(default=None, ge=0)
    job_description: str | None = None
    notes: str | None = None
    applied_at: datetime | None = None
    deadline: datetime | None = None
    tag_ids: list[uuid.UUID] | None = None
    status_note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _validate_salary_range(self) -> Self:
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValueError("salary_max must be greater than or equal to salary_min")
        return self


class JobApplicationStatusUpdate(SQLModel):
    status: ApplicationStatus
    position: int = Field(default=0, ge=0)
    note: str | None = Field(default=None, max_length=500)


class JobApplication(JobApplicationBase, table=True):
    __tablename__ = "job_application"
    __table_args__ = (
        Index("ix_job_application_owner_status_pos", "owner_id", "status", "position"),
        Index("ix_job_application_owner_deadline", "owner_id", "deadline"),
        Index("ix_job_application_owner_applied_at", "owner_id", "applied_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE", index=True
    )
    company_id: uuid.UUID = Field(
        foreign_key="company.id", nullable=False, ondelete="CASCADE", index=True
    )
    created_at: datetime = Field(
        default_factory=get_datetime_utc, sa_type=DateTime(timezone=True)
    )
    updated_at: datetime = Field(
        default_factory=get_datetime_utc, sa_type=DateTime(timezone=True)
    )

    owner: User | None = Relationship(back_populates="job_applications")
    company: Company | None = Relationship(back_populates="applications")
    tags: list[Tag] = Relationship(
        back_populates="applications", link_model=JobApplicationTag
    )
    status_history: list[StatusHistory] = Relationship(
        back_populates="application", cascade_delete=True
    )
    reminders: list[Reminder] = Relationship(
        back_populates="application", cascade_delete=True
    )


class StatusHistory(SQLModel, table=True):
    __tablename__ = "status_history"
    __table_args__ = (
        Index("ix_status_history_app_changed_at", "application_id", "changed_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    application_id: uuid.UUID = Field(
        foreign_key="job_application.id", nullable=False, ondelete="CASCADE"
    )
    changed_by_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    from_status: ApplicationStatus | None = Field(
        default=None,
        sa_type=SAEnum(
            ApplicationStatus,
            native_enum=False,
            length=32,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
    )
    to_status: ApplicationStatus = Field(
        sa_type=SAEnum(
            ApplicationStatus,
            native_enum=False,
            length=32,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
    )
    note: str | None = Field(default=None, max_length=500)
    changed_at: datetime = Field(
        default_factory=get_datetime_utc, sa_type=DateTime(timezone=True)
    )

    application: JobApplication | None = Relationship(back_populates="status_history")


class StatusHistoryPublic(SQLModel):
    id: uuid.UUID
    application_id: uuid.UUID
    changed_by_id: uuid.UUID
    from_status: ApplicationStatus | None = None
    to_status: ApplicationStatus
    note: str | None = None
    changed_at: datetime


class ReminderBase(SQLModel):
    reminder_type: ReminderType = Field(
        default=ReminderType.FOLLOW_UP,
        sa_type=SAEnum(
            ReminderType,
            native_enum=False,
            length=32,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
    )
    remind_at: datetime = Field(sa_type=DateTime(timezone=True))
    message: str = Field(min_length=1, max_length=500)


class ReminderCreate(ReminderBase):
    application_id: uuid.UUID


class ReminderUpdate(SQLModel):
    reminder_type: ReminderType | None = None
    remind_at: datetime | None = None
    message: str | None = Field(default=None, min_length=1, max_length=500)
    is_dismissed: bool | None = None


class Reminder(ReminderBase, table=True):
    __table_args__ = (
        Index("ix_reminder_due_scan", "is_sent", "is_dismissed", "remind_at"),
        Index("ix_reminder_owner_remind_at", "owner_id", "remind_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    application_id: uuid.UUID = Field(
        foreign_key="job_application.id",
        nullable=False,
        ondelete="CASCADE",
        index=True,
    )
    is_sent: bool = Field(default=False)
    sent_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    is_dismissed: bool = Field(default=False)
    created_at: datetime = Field(
        default_factory=get_datetime_utc, sa_type=DateTime(timezone=True)
    )

    owner: User | None = Relationship(back_populates="reminders")
    application: JobApplication | None = Relationship(back_populates="reminders")


class ReminderPublic(ReminderBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    application_id: uuid.UUID
    is_sent: bool
    sent_at: datetime | None = None
    is_dismissed: bool
    created_at: datetime


class RemindersPublic(SQLModel):
    data: list[ReminderPublic]
    count: int


class JobApplicationPublic(JobApplicationBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    company_id: uuid.UUID
    company: CompanyPublic | None = None
    tags: list[TagPublic] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class JobApplicationDetailPublic(JobApplicationPublic):
    status_history: list[StatusHistoryPublic] = Field(default_factory=list)
    reminders: list[ReminderPublic] = Field(default_factory=list)


class JobApplicationsPublic(SQLModel):
    data: list[JobApplicationPublic]
    count: int
