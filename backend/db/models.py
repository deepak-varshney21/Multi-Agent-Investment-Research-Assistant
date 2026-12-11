"""
SQLAlchemy ORM Models for The Research Desk.

Entities:
  1. User              - Authenticated analysts and persisted preferences
  2. Research          - Private user research mandates, status, and agent outputs
  3. AgentExecution    - Individual 7-agent execution telemetry per research run
  4. ResearchReport    - Final synthesized report content & key summaries
  5. Watchlist         - User-scoped equity watchlist with duplicate prevention
  6. RevokedToken      - Invalidated JWT refresh/access JTIs for secure logout
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    preferences_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    research_runs: Mapped[List["Research"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    watchlist_items: Mapped[List["Watchlist"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Research(Base):
    __tablename__ = "research"
    __table_args__ = (
        Index("ix_research_user_created", "user_id", "created_at"),
        Index("ix_research_user_ticker", "user_id", "ticker_symbol"),
        Index("ix_research_status", "research_status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    ticker_symbol: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(32), default="NASDAQ", nullable=False)
    research_type: Mapped[str] = mapped_column(String(64), default="complete_analysis", nullable=False)
    research_status: Mapped[str] = mapped_column(String(40), default="queued", nullable=False)
    progress_pct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    portfolio_holdings_json: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    agent_outputs_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    logs_json: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    error_summary: Mapped[Optional[Dict[str, str]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    execution_time: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    user: Mapped["User"] = relationship(back_populates="research_runs")
    agent_executions: Mapped[List["AgentExecution"]] = relationship(
        back_populates="research", cascade="all, delete-orphan", order_by="AgentExecution.step_order"
    )
    report: Mapped[Optional["ResearchReport"]] = relationship(
        back_populates="research", cascade="all, delete-orphan", uselist=False
    )


class AgentExecution(Base):
    __tablename__ = "agent_executions"
    __table_args__ = (
        Index("ix_agent_exec_research_agent", "research_id", "agent_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("research.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    agent_id: Mapped[str] = mapped_column(String(64), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Idle", nullable=False)
    execution_time: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    llm_provider: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    model: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    fallback_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    last_activity: Mapped[str] = mapped_column(Text, default="", nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    research: Mapped["Research"] = relationship(back_populates="agent_executions")


class ResearchReport(Base):
    __tablename__ = "research_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    research_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("research.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    report_content: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    valuation_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    risk_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    partial_report: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    research: Mapped["Research"] = relationship(back_populates="report")


class Watchlist(Base):
    __tablename__ = "watchlist"
    __table_args__ = (
        UniqueConstraint("user_id", "ticker_symbol", name="uq_watchlist_user_ticker"),
        Index("ix_watchlist_user_added", "user_id", "added_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    ticker_symbol: Mapped[str] = mapped_column(String(16), nullable=False)
    exchange: Mapped[str] = mapped_column(String(32), default="NASDAQ", nullable=False)
    sector: Mapped[str] = mapped_column(String(120), default="Equities", nullable=False)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="watchlist_items")


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    token_type: Mapped[str] = mapped_column(String(16), nullable=False)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
