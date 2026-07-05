"""initial database schema

Revision ID: 0001_initial_database_schema
Revises: 
Create Date: 2026-07-01 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0001_initial_database_schema"
down_revision = None
branch_labels = None
depends_on = None


user_role = sa.Enum("student", "parent", "teacher", "admin", name="user_role")
chat_session_status = sa.Enum("active", "archived", "closed", name="chat_session_status")
chat_message_sender = sa.Enum("user", "ai", name="chat_message_sender")


def upgrade() -> None:
    bind = op.get_bind()
    user_role.create(bind, checkfirst=True)
    chat_session_status.create(bind, checkfirst=True)
    chat_message_sender.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", user_role, nullable=False, server_default=sa.text("'student'")),
        sa.Column("phone_number", sa.String(length=32), nullable=True),
        sa.Column("profile_picture", sa.String(length=1024), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.UniqueConstraint("phone_number", name="uq_users_phone_number"),
    )
    op.create_index("ix_users_full_name", "users", ["full_name"])
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_phone_number", "users", ["phone_number"])
    op.create_index("ix_users_full_name_email", "users", ["full_name", "email"])

    op.create_table(
        "chat_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_title", sa.String(length=255), nullable=False),
        sa.Column("status", chat_session_status, nullable=False, server_default=sa.text("'active'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_chat_sessions_user_id", "chat_sessions", ["user_id"])
    op.create_index("ix_chat_sessions_session_title", "chat_sessions", ["session_title"])
    op.create_index("ix_chat_sessions_status", "chat_sessions", ["status"])
    op.create_index("ix_chat_sessions_user_id_status", "chat_sessions", ["user_id", "status"])

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sender", chat_message_sender, nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("response_time", sa.Float(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_chat_messages_session_id", "chat_messages", ["session_id"])
    op.create_index("ix_chat_messages_sender", "chat_messages", ["sender"])
    op.create_index("ix_chat_messages_session_id_timestamp", "chat_messages", ["session_id", "timestamp"])

    op.create_table(
        "knowledge_base",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("keywords", postgresql.ARRAY(sa.String(length=100)), nullable=False, server_default=sa.text("ARRAY[]::varchar[]")),
        sa.Column("uploaded_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_knowledge_base_category", "knowledge_base", ["category"])
    op.create_index("ix_knowledge_base_title", "knowledge_base", ["title"])
    op.create_index("ix_knowledge_base_uploaded_by", "knowledge_base", ["uploaded_by"])
    op.create_index("ix_knowledge_base_category_title", "knowledge_base", ["category", "title"])
    op.create_index("ix_knowledge_base_keywords", "knowledge_base", ["keywords"], postgresql_using="gin")

    op.create_table(
        "feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("rating >= 1 AND rating <= 5", name="ck_feedback_rating_range"),
    )
    op.create_index("ix_feedback_user_id", "feedback", ["user_id"])
    op.create_index("ix_feedback_session_id", "feedback", ["session_id"])
    op.create_index("ix_feedback_user_session", "feedback", ["user_id", "session_id"])

    op.create_table(
        "analytics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("total_queries", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("response_time", sa.Float(), nullable=False),
        sa.Column("query_category", sa.String(length=120), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_analytics_query_category", "analytics", ["query_category"])
    op.create_index("ix_analytics_user_id", "analytics", ["user_id"])
    op.create_index("ix_analytics_timestamp", "analytics", ["timestamp"])
    op.create_index("ix_analytics_user_timestamp", "analytics", ["user_id", "timestamp"])

    op.create_table(
        "telephony_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("caller_number", sa.String(length=32), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("call_duration", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("call_status", sa.String(length=32), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_telephony_logs_caller_number", "telephony_logs", ["caller_number"])
    op.create_index("ix_telephony_logs_session_id", "telephony_logs", ["session_id"])
    op.create_index("ix_telephony_logs_call_status", "telephony_logs", ["call_status"])
    op.create_index("ix_telephony_logs_timestamp", "telephony_logs", ["timestamp"])
    op.create_index("ix_telephony_logs_session_timestamp", "telephony_logs", ["session_id", "timestamp"])

    op.create_table(
        "avatar_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("avatar_state", sa.String(length=120), nullable=False),
        sa.Column("generated_voice", sa.String(length=255), nullable=True),
        sa.Column("response_latency", sa.Float(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_avatar_logs_session_id", "avatar_logs", ["session_id"])
    op.create_index("ix_avatar_logs_avatar_state", "avatar_logs", ["avatar_state"])
    op.create_index("ix_avatar_logs_timestamp", "avatar_logs", ["timestamp"])
    op.create_index("ix_avatar_logs_session_timestamp", "avatar_logs", ["session_id", "timestamp"])

    op.create_table(
        "system_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("log_level", sa.String(length=32), nullable=False),
        sa.Column("module", sa.String(length=120), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_system_logs_log_level", "system_logs", ["log_level"])
    op.create_index("ix_system_logs_module", "system_logs", ["module"])
    op.create_index("ix_system_logs_created_at", "system_logs", ["created_at"])
    op.create_index("ix_system_logs_level_module_created_at", "system_logs", ["log_level", "module", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_system_logs_level_module_created_at", table_name="system_logs")
    op.drop_index("ix_system_logs_created_at", table_name="system_logs")
    op.drop_index("ix_system_logs_module", table_name="system_logs")
    op.drop_index("ix_system_logs_log_level", table_name="system_logs")
    op.drop_table("system_logs")

    op.drop_index("ix_avatar_logs_session_timestamp", table_name="avatar_logs")
    op.drop_index("ix_avatar_logs_timestamp", table_name="avatar_logs")
    op.drop_index("ix_avatar_logs_avatar_state", table_name="avatar_logs")
    op.drop_index("ix_avatar_logs_session_id", table_name="avatar_logs")
    op.drop_table("avatar_logs")

    op.drop_index("ix_telephony_logs_session_timestamp", table_name="telephony_logs")
    op.drop_index("ix_telephony_logs_timestamp", table_name="telephony_logs")
    op.drop_index("ix_telephony_logs_call_status", table_name="telephony_logs")
    op.drop_index("ix_telephony_logs_session_id", table_name="telephony_logs")
    op.drop_index("ix_telephony_logs_caller_number", table_name="telephony_logs")
    op.drop_table("telephony_logs")

    op.drop_index("ix_analytics_user_timestamp", table_name="analytics")
    op.drop_index("ix_analytics_timestamp", table_name="analytics")
    op.drop_index("ix_analytics_user_id", table_name="analytics")
    op.drop_index("ix_analytics_query_category", table_name="analytics")
    op.drop_table("analytics")

    op.drop_index("ix_feedback_user_session", table_name="feedback")
    op.drop_index("ix_feedback_session_id", table_name="feedback")
    op.drop_index("ix_feedback_user_id", table_name="feedback")
    op.drop_table("feedback")

    op.drop_index("ix_knowledge_base_keywords", table_name="knowledge_base")
    op.drop_index("ix_knowledge_base_category_title", table_name="knowledge_base")
    op.drop_index("ix_knowledge_base_uploaded_by", table_name="knowledge_base")
    op.drop_index("ix_knowledge_base_title", table_name="knowledge_base")
    op.drop_index("ix_knowledge_base_category", table_name="knowledge_base")
    op.drop_table("knowledge_base")

    op.drop_index("ix_chat_messages_session_id_timestamp", table_name="chat_messages")
    op.drop_index("ix_chat_messages_sender", table_name="chat_messages")
    op.drop_index("ix_chat_messages_session_id", table_name="chat_messages")
    op.drop_table("chat_messages")

    op.drop_index("ix_chat_sessions_user_id_status", table_name="chat_sessions")
    op.drop_index("ix_chat_sessions_status", table_name="chat_sessions")
    op.drop_index("ix_chat_sessions_session_title", table_name="chat_sessions")
    op.drop_index("ix_chat_sessions_user_id", table_name="chat_sessions")
    op.drop_table("chat_sessions")

    op.drop_index("ix_users_full_name_email", table_name="users")
    op.drop_index("ix_users_phone_number", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_full_name", table_name="users")
    op.drop_table("users")

    bind = op.get_bind()
    chat_message_sender.drop(bind, checkfirst=True)
    chat_session_status.drop(bind, checkfirst=True)
    user_role.drop(bind, checkfirst=True)
