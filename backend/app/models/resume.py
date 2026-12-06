import uuid
from datetime import datetime

from sqlalchemy import DateTime, Text, UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel

from app.models.common import get_datetime_utc
from app.models.user import User


class ResumeBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    is_primary: bool = False


class ResumeUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    is_primary: bool | None = None


class Resume(ResumeBase, table=True):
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

    owner: User | None = Relationship(back_populates="resumes")
    versions: list[ResumeVersion] = Relationship(
        back_populates="resume",
        cascade_delete=True,
        sa_relationship_kwargs={"order_by": "ResumeVersion.version_number.desc()"},
    )


class ResumeVersion(SQLModel, table=True):
    __tablename__ = "resume_version"
    __table_args__ = (
        UniqueConstraint(
            "resume_id", "version_number", name="uq_resume_version_number"
        ),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    resume_id: uuid.UUID = Field(
        foreign_key="resume.id", nullable=False, ondelete="CASCADE", index=True
    )
    version_number: int = Field(ge=1)
    file_name: str = Field(max_length=255)
    file_path: str = Field(max_length=500)
    mime_type: str = Field(max_length=128)
    file_size_bytes: int = Field(ge=0)
    extracted_text: str = Field(default="", sa_type=Text)
    created_at: datetime = Field(
        default_factory=get_datetime_utc, sa_type=DateTime(timezone=True)
    )

    resume: Resume | None = Relationship(back_populates="versions")


class ResumeVersionSummaryPublic(SQLModel):
    id: uuid.UUID
    resume_id: uuid.UUID
    version_number: int
    file_name: str
    mime_type: str
    file_size_bytes: int
    created_at: datetime


class ResumeVersionPublic(ResumeVersionSummaryPublic):
    extracted_text: str


class ResumePublic(ResumeBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    latest_version: ResumeVersionSummaryPublic | None = None
    version_count: int = 0


class ResumeDetailPublic(ResumeBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    versions: list[ResumeVersionPublic] = Field(default_factory=list)


class ResumesPublic(SQLModel):
    data: list[ResumePublic]
    count: int
