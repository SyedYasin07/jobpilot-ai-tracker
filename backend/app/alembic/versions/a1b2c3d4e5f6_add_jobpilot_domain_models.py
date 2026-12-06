"""Add JobPilot domain models

Revision ID: a1b2c3d4e5f6
Revises: fe56fa70289e
Create Date: 2026-12-06 11:21:00.000000

"""
from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes


# revision identifiers, used by Alembic.
revision = "a1b2c3d4e5f6"
down_revision = "fe56fa70289e"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "company",
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column("website", sqlmodel.sql.sqltypes.AutoString(length=500), nullable=True),
        sa.Column("industry", sqlmodel.sql.sqltypes.AutoString(length=120), nullable=True),
        sa.Column("location", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_company_owner_id", "company", ["owner_id"], unique=False)
    op.create_index("ix_company_owner_name", "company", ["owner_id", "name"], unique=False)

    op.create_table(
        "tag",
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(length=64), nullable=False),
        sa.Column("color", sqlmodel.sql.sqltypes.AutoString(length=32), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("owner_id", "name", name="uq_tag_owner_name"),
    )
    op.create_index("ix_tag_owner_id", "tag", ["owner_id"], unique=False)

    op.create_table(
        "resume",
        sa.Column("title", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_resume_owner_id", "resume", ["owner_id"], unique=False)

    op.create_table(
        "resume_version",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resume_id", sa.Uuid(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("file_name", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column("file_path", sqlmodel.sql.sqltypes.AutoString(length=500), nullable=False),
        sa.Column("mime_type", sqlmodel.sql.sqltypes.AutoString(length=128), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resume.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("resume_id", "version_number", name="uq_resume_version_number"),
    )
    op.create_index(
        "ix_resume_version_resume_id", "resume_version", ["resume_id"], unique=False
    )

    op.create_table(
        "job_application",
        sa.Column("title", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column("url", sqlmodel.sql.sqltypes.AutoString(length=1000), nullable=True),
        sa.Column("location", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=True),
        sa.Column("salary_min", sa.Integer(), nullable=True),
        sa.Column("salary_max", sa.Integer(), nullable=True),
        sa.Column(
            "salary_currency",
            sqlmodel.sql.sqltypes.AutoString(length=10),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "wishlist",
                "applied",
                "interview",
                "offer",
                "rejected",
                name="applicationstatus",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("job_description", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["company.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_job_application_company_id", "job_application", ["company_id"], unique=False
    )
    op.create_index(
        "ix_job_application_owner_applied_at",
        "job_application",
        ["owner_id", "applied_at"],
        unique=False,
    )
    op.create_index(
        "ix_job_application_owner_deadline",
        "job_application",
        ["owner_id", "deadline"],
        unique=False,
    )
    op.create_index(
        "ix_job_application_owner_id", "job_application", ["owner_id"], unique=False
    )
    op.create_index(
        "ix_job_application_owner_status_pos",
        "job_application",
        ["owner_id", "status", "position"],
        unique=False,
    )

    op.create_table(
        "job_application_tag",
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("tag_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["application_id"], ["job_application.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["tag_id"], ["tag.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("application_id", "tag_id"),
    )

    op.create_table(
        "status_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("changed_by_id", sa.Uuid(), nullable=False),
        sa.Column(
            "from_status",
            sa.Enum(
                "wishlist",
                "applied",
                "interview",
                "offer",
                "rejected",
                name="applicationstatus",
                native_enum=False,
                length=32,
            ),
            nullable=True,
        ),
        sa.Column(
            "to_status",
            sa.Enum(
                "wishlist",
                "applied",
                "interview",
                "offer",
                "rejected",
                name="applicationstatus",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("note", sqlmodel.sql.sqltypes.AutoString(length=500), nullable=True),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["application_id"], ["job_application.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["changed_by_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_status_history_app_changed_at",
        "status_history",
        ["application_id", "changed_at"],
        unique=False,
    )

    op.create_table(
        "reminder",
        sa.Column(
            "reminder_type",
            sa.Enum(
                "follow_up",
                "deadline",
                "custom",
                name="remindertype",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("remind_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("message", sqlmodel.sql.sqltypes.AutoString(length=500), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("is_sent", sa.Boolean(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_dismissed", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["application_id"], ["job_application.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_reminder_application_id", "reminder", ["application_id"], unique=False
    )
    op.create_index(
        "ix_reminder_due_scan",
        "reminder",
        ["is_sent", "is_dismissed", "remind_at"],
        unique=False,
    )
    op.create_index(
        "ix_reminder_owner_remind_at",
        "reminder",
        ["owner_id", "remind_at"],
        unique=False,
    )


def downgrade():
    op.drop_index("ix_reminder_owner_remind_at", table_name="reminder")
    op.drop_index("ix_reminder_due_scan", table_name="reminder")
    op.drop_index("ix_reminder_application_id", table_name="reminder")
    op.drop_table("reminder")

    op.drop_index("ix_status_history_app_changed_at", table_name="status_history")
    op.drop_table("status_history")

    op.drop_table("job_application_tag")

    op.drop_index("ix_job_application_owner_status_pos", table_name="job_application")
    op.drop_index("ix_job_application_owner_id", table_name="job_application")
    op.drop_index("ix_job_application_owner_deadline", table_name="job_application")
    op.drop_index("ix_job_application_owner_applied_at", table_name="job_application")
    op.drop_index("ix_job_application_company_id", table_name="job_application")
    op.drop_table("job_application")

    op.drop_index("ix_resume_version_resume_id", table_name="resume_version")
    op.drop_table("resume_version")

    op.drop_index("ix_resume_owner_id", table_name="resume")
    op.drop_table("resume")

    op.drop_index("ix_tag_owner_id", table_name="tag")
    op.drop_table("tag")

    op.drop_index("ix_company_owner_name", table_name="company")
    op.drop_index("ix_company_owner_id", table_name="company")
    op.drop_table("company")
