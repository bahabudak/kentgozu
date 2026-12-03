from datetime import datetime, timezone
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SensitivePlace
from app.schemas import PriorityBreakdown
from app.services.dedup import haversine_meters

SENSITIVE_PLACE_RADIUS_M = 200.0


def urgency_level_from_score(score: int) -> Literal["kritik", "yuksek", "orta", "dusuk"]:
    """PROJE.md Bölüm 8 eşiklerine göre öncelik/aciliyet etiketini döndürür."""
    if score >= 80:
        return "kritik"
    if score >= 60:
        return "yuksek"
    if score >= 30:
        return "orta"
    return "dusuk"


def has_nearby_sensitive_place(db: Session, latitude: float, longitude: float) -> bool:
    """200 m içinde okul, hastane veya kreş olup olmadığını kontrol eder."""
    places = db.scalars(select(SensitivePlace)).all()
    return any(
        haversine_meters(latitude, longitude, place.latitude, place.longitude) <= SENSITIVE_PLACE_RADIUS_M
        for place in places
    )


def calculate_priority(
    db: Session,
    *,
    ai_urgency: int,
    report_count: int,
    latitude: float,
    longitude: float,
    created_at: datetime | None = None,
) -> PriorityBreakdown:
    """0–100 arası modüler öncelik puanı hesaplar (PROJE.md Bölüm 8 formülü)."""
    clamped_urgency = max(0, min(100, ai_urgency))
    duplicate_bonus = min(20, 5 * max(0, report_count - 1))
    sensitive_bonus = 10 if has_nearby_sensitive_place(db, latitude, longitude) else 0

    age_days = 0
    if created_at is not None:
        ref = created_at if created_at.tzinfo is not None else created_at.replace(tzinfo=timezone.utc)
        age_days = max(0, (datetime.now(timezone.utc) - ref).days)
    age_bonus = min(10, 2 * age_days)

    total = min(100, clamped_urgency + duplicate_bonus + sensitive_bonus + age_bonus)
    return PriorityBreakdown(
        ai_urgency=clamped_urgency,
        duplicate_bonus=duplicate_bonus,
        sensitive_place_bonus=sensitive_bonus,
        age_bonus=age_bonus,
        total_score=total,
        priority_level=urgency_level_from_score(total),
    )
