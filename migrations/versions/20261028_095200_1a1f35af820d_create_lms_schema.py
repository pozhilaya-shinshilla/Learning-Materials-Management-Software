"""create lms schema

Revision ID: 1a1f35af820d
Revises:
Create Date: 2026-10-28 09:52:00.576846+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "1a1f35af820d"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# Нативные enum-типы PostgreSQL создаются вместе с таблицами в `upgrade`, а Alembic не удаляет
# их сам. Без явного `DROP TYPE` повторный `upgrade` после `downgrade` упал бы с
# «type already exists».
ENUM_TYPES = ("event_type", "file_type", "account_status", "user_role")


def upgrade() -> None:
    """Создать таблицы LMS: users, disciplines, topics, materials, favorites, events."""
    op.create_table(
        "disciplines",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_disciplines")),
    )
    op.create_index(
        "uq_disciplines_lower_name", "disciplines", [sa.literal_column("lower(name)")], unique=True
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("login", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.Enum("student", "teacher", "admin", name="user_role"), nullable=False),
        sa.Column(
            "status",
            sa.Enum("active", "blocked", name="account_status"),
            server_default="active",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("login", name=op.f("uq_users_login")),
    )
    op.create_index(
        "uq_users_lower_email", "users", [sa.literal_column("lower(email)")], unique=True
    )
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column(
            "event_type",
            sa.Enum(
                "user_logged_in",
                "user_login_failed",
                "user_logged_out",
                "material_created",
                "material_edited",
                "material_edit_undone",
                "material_deleted",
                "material_downloaded",
                "file_uploaded",
                "favorite_added",
                "favorite_removed",
                "discipline_created",
                "discipline_renamed",
                "topic_created",
                "topic_renamed",
                "user_account_changed",
                "user_role_changed",
                "user_blocked",
                "user_unblocked",
                "password_reset_requested",
                "password_reset",
                name="event_type",
            ),
            nullable=False,
        ),
        sa.Column("target", sa.String(length=255), nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_events_user_id_users"), ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_events")),
    )
    op.create_index(op.f("ix_events_occurred_at"), "events", ["occurred_at"], unique=False)
    op.create_index(op.f("ix_events_user_id"), "events", ["user_id"], unique=False)
    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.ForeignKeyConstraint(
            ["discipline_id"],
            ["disciplines.id"],
            name=op.f("fk_topics_discipline_id_disciplines"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_topics")),
        sa.UniqueConstraint("id", "discipline_id", name="uq_topics_id_discipline_id"),
    )
    op.create_index(
        "uq_topics_discipline_id_lower_name",
        "topics",
        ["discipline_id", sa.literal_column("lower(name)")],
        unique=True,
    )
    op.create_table(
        "materials",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("discipline_id", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=True),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column(
            "file_type",
            sa.Enum("pdf", "docx", "pptx", "xlsx", "jpg", "png", name="file_type"),
            nullable=False,
        ),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "file_size_bytes >= 0", name=op.f("ck_materials_file_size_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["users.id"],
            name=op.f("fk_materials_author_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id", "discipline_id"],
            ["topics.id", "topics.discipline_id"],
            name="fk_materials_topic_id_discipline_id_topics",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_materials")),
    )
    op.create_index(op.f("ix_materials_author_id"), "materials", ["author_id"], unique=False)
    op.create_index(
        "ix_materials_discipline_id_topic_id",
        "materials",
        ["discipline_id", "topic_id"],
        unique=False,
    )
    op.create_index(op.f("ix_materials_title"), "materials", ["title"], unique=False)
    op.create_index(op.f("ix_materials_uploaded_at"), "materials", ["uploaded_at"], unique=False)
    op.create_table(
        "favorites",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("material_id", sa.Integer(), nullable=False),
        sa.Column(
            "added_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["material_id"],
            ["materials.id"],
            name=op.f("fk_favorites_material_id_materials"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_favorites_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", "material_id", name=op.f("pk_favorites")),
    )
    op.create_index(op.f("ix_favorites_material_id"), "favorites", ["material_id"], unique=False)


def downgrade() -> None:
    """Удалить таблицы LMS и enum-типы: вернуть состояние до миграции."""
    op.drop_index(op.f("ix_favorites_material_id"), table_name="favorites")
    op.drop_table("favorites")
    op.drop_index(op.f("ix_materials_uploaded_at"), table_name="materials")
    op.drop_index(op.f("ix_materials_title"), table_name="materials")
    op.drop_index("ix_materials_discipline_id_topic_id", table_name="materials")
    op.drop_index(op.f("ix_materials_author_id"), table_name="materials")
    op.drop_table("materials")
    op.drop_index("uq_topics_discipline_id_lower_name", table_name="topics")
    op.drop_table("topics")
    op.drop_index(op.f("ix_events_user_id"), table_name="events")
    op.drop_index(op.f("ix_events_occurred_at"), table_name="events")
    op.drop_table("events")
    op.drop_index("uq_users_lower_email", table_name="users")
    op.drop_table("users")
    op.drop_index("uq_disciplines_lower_name", table_name="disciplines")
    op.drop_table("disciplines")

    for enum_name in ENUM_TYPES:
        op.execute(f"DROP TYPE {enum_name}")

