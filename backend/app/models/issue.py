from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, Integer, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IssueStatus


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Issue(Base):
    """Aynı konumdaki benzer bildirimlerin birleştirildiği tekil olay kaydı."""

    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tracking_code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"))
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"))
    neighborhood_id: Mapped[int | None] = mapped_column(ForeignKey("neighborhoods.id", ondelete="SET NULL"))
    team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id", ondelete="SET NULL"))

    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    address_text: Mapped[str | None] = mapped_column(String(300))

    title: Mapped[str | None] = mapped_column(String(200))
    ai_summary: Mapped[str | None] = mapped_column(Text)
    ai_urgency: Mapped[int] = mapped_column(SmallInteger, default=30, nullable=False)
    priority_score: Mapped[int] = mapped_column(SmallInteger, default=30, nullable=False, index=True)
    report_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[IssueStatus] = mapped_column(
        Enum(
            IssueStatus,
            name="issue_status",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=IssueStatus.OPEN,
        nullable=False,
        index=True,
    )
    resolved_photo: Mapped[str | None] = mapped_column(String(300))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    category = relationship("Category")
    department = relationship("Department")
    team = relationship("Team")
    reports: Mapped[list["Report"]] = relationship(
        back_populates="issue",
        cascade="all, delete-orphan",
        order_by="Report.created_at.desc()",
    )
    history: Mapped[list["IssueHistory"]] = relationship(
        back_populates="issue",
        cascade="all, delete-orphan",
        order_by="IssueHistory.created_at.desc()",
    )


class Report(Base):
    """Vatandaşın veya muhtarın yaptığı tekil bildirim."""

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    issue_id: Mapped[int] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    photo_path: Mapped[str | None] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    ai_raw: Mapped[dict[str, Any] | None] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    ai_confidence: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    issue: Mapped[Issue] = relationship(back_populates="reports")


class IssueHistory(Base):
    """Olay durum ve öncelik skoru değişiklik logları."""

    __tablename__ = "issue_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    issue_id: Mapped[int] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    old_status: Mapped[IssueStatus | None] = mapped_column(
        Enum(
            IssueStatus,
            name="issue_status",
            values_callable=lambda obj: [e.value for e in obj],
        )
    )
    new_status: Mapped[IssueStatus | None] = mapped_column(
        Enum(
            IssueStatus,
            name="issue_status",
            values_callable=lambda obj: [e.value for e in obj],
        )
    )
    old_priority: Mapped[int | None] = mapped_column(SmallInteger)
    new_priority: Mapped[int | None] = mapped_column(SmallInteger)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    issue: Mapped[Issue] = relationship(back_populates="history")
