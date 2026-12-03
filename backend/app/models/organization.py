from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UserRole


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Department(Base):
    """Belediye birimleri ve dış kurumlar (Fen İşleri, İZSU vb.)."""

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_external: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    categories: Mapped[list["Category"]] = relationship(back_populates="department")
    teams: Mapped[list["Team"]] = relationship(back_populates="department")
    users: Mapped[list["User"]] = relationship(back_populates="department")


class Category(Base):
    """Sorun kategorileri, varsayılan birimi, taban aciliyeti ve birleştirme yarıçapı."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"))
    base_urgency: Mapped[int] = mapped_column(SmallInteger, default=30, nullable=False)
    dedup_radius_m: Mapped[int] = mapped_column(Integer, default=50, nullable=False)

    department: Mapped[Department | None] = relationship(back_populates="categories")


class Neighborhood(Base):
    """Mahalle kayıtları (muhtarlık ve bölgesel raporlama için)."""

    __tablename__ = "neighborhoods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    district: Mapped[str] = mapped_column(String(120), nullable=False)


class User(Base):
    """Vatandaş, operatör, saha personeli, muhtar ve yönetici kullanıcıları."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="user_role",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=UserRole.CITIZEN,
        nullable=False,
    )
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"))
    neighborhood_id: Mapped[int | None] = mapped_column(ForeignKey("neighborhoods.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    department: Mapped[Department | None] = relationship(back_populates="users")


class Team(Base):
    """Birimlere bağlı saha ekipleri."""

    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)

    department: Mapped[Department] = relationship(back_populates="teams")


class SensitivePlace(Base):
    """Okul, hastane, kreş gibi öncelik bonusu sağlayan hassas konumlar."""

    __tablename__ = "sensitive_places"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
