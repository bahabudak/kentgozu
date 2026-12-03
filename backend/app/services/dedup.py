import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Issue, IssueStatus

EARTH_RADIUS_M = 6_371_000.0


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """İki WGS84 koordinatı arasındaki yaklaşık mesafeyi metre cinsinden hesaplar."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_M * c


def find_duplicate_issue(
    db: Session,
    *,
    category_id: int | None,
    latitude: float,
    longitude: float,
    radius_m: int,
    lookback_days: int = 14,
) -> Issue | None:
    """Aynı kategoride, kapanmamış ve son N gün içinde açılmış en yakın mükerrer olayı bulur.

    Not: PostGIS etkinleştirildiğinde bu sorgu ST_DWithin ile DB seviyesine taşınabilir.
    """
    if category_id is None:
        return None

    cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)
    candidates = db.scalars(
        select(Issue).where(
            Issue.category_id == category_id,
            Issue.status.not_in([IssueStatus.RESOLVED, IssueStatus.REJECTED]),
            Issue.created_at >= cutoff,
        )
    ).all()

    closest_issue: Issue | None = None
    closest_distance = float("inf")
    for issue in candidates:
        dist = haversine_meters(latitude, longitude, issue.latitude, issue.longitude)
        if dist <= radius_m and dist < closest_distance:
            closest_distance = dist
            closest_issue = issue

    return closest_issue
