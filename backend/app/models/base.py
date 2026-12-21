import enum
from datetime import datetime

from sqlalchemy import DateTime, TypeDecorator
from sqlalchemy.orm import DeclarativeBase

from app.core.time import to_tr_tz


class TZDateTime(TypeDecorator):
    """SQLite dahil tüm veritabanlarında Europe/Istanbul timezone-aware zaman saklar ve döndürür."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect):
        if value is None:
            return None
        normalized = to_tr_tz(value)
        if dialect.name == "sqlite":
            return normalized.replace(tzinfo=None)
        return normalized

    def process_result_value(self, value: datetime | None, dialect):
        return to_tr_tz(value)


class Base(DeclarativeBase):
    """Tüm SQLAlchemy modelleri için temel sınıf."""


class UserRole(str, enum.Enum):
    """Sistem kullanıcı rolleri."""

    CITIZEN = "citizen"
    OPERATOR = "operator"
    FIELD = "field"
    MUHTAR = "muhtar"
    ADMIN = "admin"


class IssueStatus(str, enum.Enum):
    """Olay yaşam döngüsü durumları."""

    CLASSIFYING = "classifying"
    MANUAL_REVIEW = "manual_review"
    OPEN = "open"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    REJECTED = "rejected"
