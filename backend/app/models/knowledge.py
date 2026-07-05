from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin
from app.models.common import UUIDPrimaryKeyMixin
from app.models.enums import KnowledgeStatus

if TYPE_CHECKING:
    from app.models.user import User


class KnowledgeCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "knowledge_categories"

    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"), index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    articles: Mapped[list[KnowledgeArticle]] = relationship(back_populates="category", cascade="all, delete-orphan")  # type: ignore[name-defined]
    documents: Mapped[list[KnowledgeDocument]] = relationship(back_populates="category", cascade="all, delete-orphan")  # type: ignore[name-defined]
    faqs: Mapped[list[KnowledgeFAQ]] = relationship(back_populates="category", cascade="all, delete-orphan")  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_knowledge_categories_name_active", "name", "is_active"),
    )


class KnowledgeArticle(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "knowledge_articles"

    category_id: Mapped[UUID] = mapped_column(ForeignKey("knowledge_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    keywords: Mapped[list[str]] = mapped_column(
        ARRAY(String(100)),
        nullable=False,
        default=list,
        server_default=text("ARRAY[]::varchar[]"),
    )
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String(50)),
        nullable=False,
        default=list,
        server_default=text("ARRAY[]::varchar[]"),
    )
    status: Mapped[KnowledgeStatus] = mapped_column(
        Enum(KnowledgeStatus, name="knowledge_status", native_enum=True),
        nullable=False,
        default=KnowledgeStatus.DRAFT,
        server_default=text("'draft'"),
        index=True,
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    updated_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    category: Mapped[KnowledgeCategory] = relationship(back_populates="articles")  # type: ignore[name-defined]
    creator: Mapped[User | None] = relationship(back_populates="knowledge_articles_created", foreign_keys=[created_by])  # type: ignore[name-defined]
    editor: Mapped[User | None] = relationship(back_populates="knowledge_articles_updated", foreign_keys=[updated_by])  # type: ignore[name-defined]
    documents: Mapped[list[KnowledgeDocument]] = relationship(back_populates="article")  # type: ignore[name-defined]

    __table_args__ = (
        UniqueConstraint("category_id", "title", name="uq_knowledge_articles_category_title"),
        Index("ix_knowledge_articles_category_status", "category_id", "status"),
        Index("ix_knowledge_articles_title_status", "title", "status"),
        Index("ix_knowledge_articles_keywords", "keywords", postgresql_using="gin"),
        Index("ix_knowledge_articles_tags", "tags", postgresql_using="gin"),
    )


class KnowledgeDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "knowledge_documents"

    category_id: Mapped[UUID] = mapped_column(ForeignKey("knowledge_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    article_id: Mapped[UUID | None] = mapped_column(ForeignKey("knowledge_articles.id", ondelete="SET NULL"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[list[str]] = mapped_column(
        ARRAY(String(100)),
        nullable=False,
        default=list,
        server_default=text("ARRAY[]::varchar[]"),
    )
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String(50)),
        nullable=False,
        default=list,
        server_default=text("ARRAY[]::varchar[]"),
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default=text("1"))
    status: Mapped[KnowledgeStatus] = mapped_column(
        Enum(KnowledgeStatus, name="knowledge_status", native_enum=True),
        nullable=False,
        default=KnowledgeStatus.DRAFT,
        server_default=text("'draft'"),
        index=True,
    )
    uploaded_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    category: Mapped[KnowledgeCategory] = relationship(back_populates="documents")  # type: ignore[name-defined]
    article: Mapped[KnowledgeArticle | None] = relationship(back_populates="documents")  # type: ignore[name-defined]
    uploader: Mapped[User | None] = relationship(back_populates="knowledge_documents_uploaded", foreign_keys=[uploaded_by])  # type: ignore[name-defined]
    versions: Mapped[list[KnowledgeDocumentVersion]] = relationship(back_populates="document", cascade="all, delete-orphan")  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_knowledge_documents_category_status", "category_id", "status"),
        Index("ix_knowledge_documents_title_status", "title", "status"),
        Index("ix_knowledge_documents_keywords", "keywords", postgresql_using="gin"),
        Index("ix_knowledge_documents_tags", "tags", postgresql_using="gin"),
    )


class KnowledgeDocumentVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "document_versions"

    document_id: Mapped[UUID] = mapped_column(ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    modified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    document: Mapped[KnowledgeDocument] = relationship(back_populates="versions")  # type: ignore[name-defined]
    editor: Mapped[User | None] = relationship(back_populates="knowledge_document_versions_created", foreign_keys=[created_by])  # type: ignore[name-defined]

    __table_args__ = (
        UniqueConstraint("document_id", "version_number", name="uq_document_versions_document_version"),
        Index("ix_document_versions_document_created_at", "document_id", "created_at"),
    )


class KnowledgeFAQ(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "faqs"

    category_id: Mapped[UUID] = mapped_column(ForeignKey("knowledge_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    question: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    keywords: Mapped[list[str]] = mapped_column(
        ARRAY(String(100)),
        nullable=False,
        default=list,
        server_default=text("ARRAY[]::varchar[]"),
    )
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String(50)),
        nullable=False,
        default=list,
        server_default=text("ARRAY[]::varchar[]"),
    )
    status: Mapped[KnowledgeStatus] = mapped_column(
        Enum(KnowledgeStatus, name="knowledge_status", native_enum=True),
        nullable=False,
        default=KnowledgeStatus.DRAFT,
        server_default=text("'draft'"),
        index=True,
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    updated_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    category: Mapped[KnowledgeCategory] = relationship(back_populates="faqs")  # type: ignore[name-defined]
    creator: Mapped[User | None] = relationship(back_populates="knowledge_faqs_created", foreign_keys=[created_by])  # type: ignore[name-defined]
    editor: Mapped[User | None] = relationship(back_populates="knowledge_faqs_updated", foreign_keys=[updated_by])  # type: ignore[name-defined]

    __table_args__ = (
        UniqueConstraint("category_id", "question", name="uq_faqs_category_question"),
        Index("ix_faqs_category_status", "category_id", "status"),
        Index("ix_faqs_question_status", "question", "status"),
        Index("ix_faqs_keywords", "keywords", postgresql_using="gin"),
        Index("ix_faqs_tags", "tags", postgresql_using="gin"),
    )
