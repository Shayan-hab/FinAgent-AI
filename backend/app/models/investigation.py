"""Investigations, evidence, STR drafts, analyst decisions."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, SmallInteger, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import UUIDPrimaryKeyMixin


class Investigation(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "investigations"

    investigation_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    transaction_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("transactions.id"), nullable=False, index=True
    )
    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True
    )
    initial_risk_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    investigation_status: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    investigation_risk_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    assigned_analyst_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    langgraph_thread_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    iteration_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    transaction = relationship("Transaction", back_populates="investigations")
    customer = relationship("Customer", back_populates="investigations")
    assigned_analyst = relationship(
        "User",
        back_populates="assigned_investigations",
        foreign_keys=[assigned_analyst_id],
    )
    agent_logs = relationship("AgentExecutionLog", back_populates="investigation")
    evidence_records = relationship("EvidenceRecord", back_populates="investigation")
    investigation_reports = relationship("InvestigationReport", back_populates="investigation")
    str_drafts = relationship("StrDraft", back_populates="investigation")
    analyst_decisions = relationship("AnalystDecision", back_populates="investigation")


class AgentExecutionLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "agent_execution_logs"

    investigation_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True
    )
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    execution_status: Mapped[str] = mapped_column(String(50), nullable=False)
    input_summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    output_summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    investigation = relationship("Investigation", back_populates="agent_logs")


class EvidenceRecord(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "evidence_records"

    investigation_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True
    )
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(100), nullable=False)
    evidence_source: Mapped[str] = mapped_column(String(100), nullable=False)
    evidence_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    evidence_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(50), nullable=False)

    investigation = relationship("Investigation", back_populates="evidence_records")


class InvestigationReport(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "investigation_reports"

    investigation_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True
    )
    report_version: Mapped[int] = mapped_column(Integer, nullable=False)
    report_content: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    investigation = relationship("Investigation", back_populates="investigation_reports")


class StrDraft(UUIDPrimaryKeyMixin, Base):
    """Pakistan STR preparation draft — never auto-submitted to FMU."""

    __tablename__ = "str_drafts"
    __table_args__ = (UniqueConstraint("investigation_id", "report_version", name="uq_str_draft_version"),)

    investigation_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True
    )
    report_version: Mapped[int] = mapped_column(Integer, nullable=False)
    report_content: Mapped[dict] = mapped_column(JSONB, nullable=False)
    report_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)
    template_id: Mapped[str] = mapped_column(String(100), nullable=False)
    report_status: Mapped[str] = mapped_column(String(50), nullable=False, default="draft")
    filing_status: Mapped[str] = mapped_column(String(50), nullable=False, default="not_submitted")
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    investigation = relationship("Investigation", back_populates="str_drafts")


class AnalystDecision(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "analyst_decisions"

    investigation_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("investigations.id"), nullable=False, index=True
    )
    analyst_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    decision: Mapped[str] = mapped_column(String(50), nullable=False)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    previous_report_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    updated_report_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    investigation = relationship("Investigation", back_populates="analyst_decisions")
    analyst = relationship("User", back_populates="analyst_decisions")
