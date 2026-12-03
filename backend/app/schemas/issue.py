from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.base import IssueStatus


class ClassificationResult(BaseModel):
    """PROJE.md Bölüm 7 ile uyumlu yapay zeka/taslak sınıflandırma çıktısı."""

    is_valid_report: bool = True
    category_code: Literal[
        "OPEN_MANHOLE",
        "WATER_PIPE_BURST",
        "SEWAGE_OVERFLOW",
        "FALLEN_TREE",
        "POTHOLE",
        "SIDEWALK_DAMAGE",
        "GARBAGE_OVERFLOW",
        "ILLEGAL_DUMPING",
        "STREETLIGHT",
        "PARK_EQUIPMENT",
        "TRAFFIC_SIGN",
        "OTHER",
    ]
    urgency_score: int = Field(ge=0, le=100)
    urgency_level: Literal["kritik", "yuksek", "orta", "dusuk"]
    hazards: list[str] = Field(default_factory=list)
    title: str = Field(max_length=200)
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)


class PriorityBreakdown(BaseModel):
    """Öncelik puanının (0–100) şeffaf hesap detayı."""

    ai_urgency: int
    duplicate_bonus: int
    sensitive_place_bonus: int
    age_bonus: int
    total_score: int = Field(ge=0, le=100)
    priority_level: Literal["kritik", "yuksek", "orta", "dusuk"]


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int
    user_id: int | None
    photo_path: str | None
    description: str | None
    latitude: float
    longitude: float
    ai_raw: dict[str, Any] | None
    ai_confidence: float | None
    created_at: datetime


class IssueHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int
    user_id: int | None
    old_status: IssueStatus | None
    new_status: IssueStatus | None
    old_priority: int | None
    new_priority: int | None
    note: str | None
    created_at: datetime


class IssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_code: str
    category_id: int | None
    department_id: int | None
    team_id: int | None
    latitude: float
    longitude: float
    address_text: str | None
    title: str | None
    ai_summary: str | None
    ai_urgency: int
    priority_score: int
    priority_level: Literal["kritik", "yuksek", "orta", "dusuk"] | None = None
    report_count: int
    status: IssueStatus
    resolved_photo: str | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class IssueDetailRead(IssueRead):
    reports: list[ReportRead] = Field(default_factory=list)
    history: list[IssueHistoryRead] = Field(default_factory=list)


class ReportSubmissionResponse(BaseModel):
    """Bildirim oluşturma yanıtı: oluşturulan veya birleştirilen olay özeti."""

    merged: bool
    report: ReportRead
    issue: IssueRead
    classification: ClassificationResult
    priority_breakdown: PriorityBreakdown


class IssueStatusUpdate(BaseModel):
    """Durum, ekip atama veya aciliyet/öncelik güncelleme isteği."""

    status: IssueStatus | None = None
    team_id: int | None = None
    ai_urgency: int | None = Field(default=None, ge=0, le=100)
    note: str | None = Field(default=None, max_length=1000)
