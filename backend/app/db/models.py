import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.db.database import Base


def utc_now():
    return datetime.now(timezone.utc)


def generate_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    theme_preference = Column(String(16), default="dark", nullable=False)
    ai_provider = Column(String(32), default="gemini", nullable=False)
    ai_api_key_encrypted = Column(Text, default="", nullable=False)
    retention_days = Column(Integer, default=90, nullable=False)
    reset_token = Column(String(128), nullable=True)
    reset_token_expires = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="owner", cascade="all, delete-orphan")
    activities = relationship("ActivityLog", back_populates="owner", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=False)
    page_count = Column(Integer, default=0, nullable=False)
    category = Column(String(80), default="General Contract", nullable=False)
    status = Column(String(40), default="uploaded", nullable=False)  # uploaded | extracting | extracted | analyzing | analyzed | error
    is_ocr = Column(Boolean, default=False, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)
    error_message = Column(Text, nullable=True)
    extracted_text = Column(Text, default="", nullable=False)
    pages_json = Column(Text, default="[]", nullable=False)  # JSON list of {"page": int, "text": str}
    file_path = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    owner = relationship("User", back_populates="documents")
    analysis = relationship("Analysis", back_populates="document", uselist=False, cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="document", cascade="all, delete-orphan")


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), unique=True, nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_used = Column(String(40), nullable=False)
    model_used = Column(String(80), nullable=False)
    executive_summary = Column(Text, nullable=False)
    document_category = Column(String(80), default="Legal Agreement", nullable=False)
    overall_risk_score = Column(Integer, default=0, nullable=False)  # 0-100
    risk_level = Column(String(24), default="Informational", nullable=False)  # Critical | High | Medium | Low | Informational
    review_priority = Column(String(40), default="Standard Review", nullable=False)
    parties_json = Column(Text, default="[]", nullable=False)
    dates_deadlines_json = Column(Text, default="[]", nullable=False)
    clauses_json = Column(Text, default="[]", nullable=False)
    missing_clauses_json = Column(Text, default="[]", nullable=False)
    unusual_conditions_json = Column(Text, default="[]", nullable=False)
    risk_distribution_json = Column(Text, default="{}", nullable=False)
    recommendations_json = Column(Text, default="[]", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    document = relationship("Document", back_populates="analysis")
    owner = relationship("User", back_populates="analyses")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(16), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    page_references_json = Column(Text, default="[]", nullable=False)
    follow_up_questions_json = Column(Text, default="[]", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    document = relationship("Document", back_populates="chat_messages")


class Comparison(Base):
    __tablename__ = "comparisons"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    doc_a_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    doc_b_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    doc_a_name = Column(String(255), nullable=False)
    doc_b_name = Column(String(255), nullable=False)
    provider_used = Column(String(40), nullable=False)
    result_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action = Column(String(80), nullable=False)
    target_name = Column(String(255), nullable=False)
    details = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    owner = relationship("User", back_populates="activities")


class ClauseAnnotation(Base):
    __tablename__ = "clause_annotations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    clause_index = Column(Integer, nullable=False)
    clause_title = Column(String(255), nullable=False)
    status = Column(String(32), default="pending", nullable=False)  # pending | approved | flagged | escalated
    note = Column(Text, default="", nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
