import enum

from sqlalchemy.orm import DeclarativeBase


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
