from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models import IssueStatus
from app.schemas import (
    IssueDetailRead,
    IssueRead,
    IssueStatusUpdate,
    ReportSubmissionResponse,
)
from app.services import issue_service
from app.services.storage import save_upload_photo

router = APIRouter()


@router.post(
    "/reports",
    response_model=ReportSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Yeni bildirim oluştur (fotoğraf, konum, açıklama)",
)
async def create_report(
    latitude: float = Form(..., ge=-90, le=90, description="Enlem (WGS84)"),
    longitude: float = Form(..., ge=-180, le=180, description="Boylam (WGS84)"),
    description: str | None = Form(default=None, description="Sorun açıklaması"),
    address_text: str | None = Form(default=None, max_length=300, description="Açık adres"),
    category_hint: str | None = Form(
        default=None,
        description="Opsiyonel kategori kodu (ör. OPEN_MANHOLE, POTHOLE)",
    ),
    photo: UploadFile | None = File(default=None, description="Sorun fotoğrafı (JPEG/PNG/WEBP/HEIC)"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    photo_path = await save_upload_photo(photo, settings)
    return issue_service.submit_report(
        db,
        latitude=latitude,
        longitude=longitude,
        description=description,
        address_text=address_text,
        photo_path=photo_path,
        category_hint=category_hint,
        user_id=None,
        settings=settings,
    )


@router.get(
    "/issues",
    response_model=list[IssueRead],
    summary="Olayları öncelik sırasına göre listele",
)
def get_issues(
    status_filter: IssueStatus | None = Query(default=None, alias="status"),
    department_id: int | None = Query(default=None),
    category_id: int | None = Query(default=None),
    min_priority: int | None = Query(default=None, ge=0, le=100),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return issue_service.list_issues(
        db,
        status_filter=status_filter,
        department_id=department_id,
        category_id=category_id,
        min_priority=min_priority,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/issues/{issue_id}",
    response_model=IssueDetailRead,
    summary="Olay detayını, bağlı bildirimleri ve durum/öncelik loglarını getir",
)
def get_issue(issue_id: int, db: Session = Depends(get_db)):
    return issue_service.get_issue_detail(db, issue_id=issue_id)


@router.get(
    "/track/{tracking_code}",
    response_model=IssueDetailRead,
    summary="Takip kodu ile olay durumunu sorgula",
)
def track_issue(tracking_code: str, db: Session = Depends(get_db)):
    return issue_service.get_issue_detail(db, tracking_code=tracking_code)


@router.patch(
    "/issues/{issue_id}/status",
    response_model=IssueDetailRead,
    summary="Olay durumunu, ekip atamasını veya aciliyet puanını güncelle",
)
def update_issue_status(
    issue_id: int,
    payload: IssueStatusUpdate,
    db: Session = Depends(get_db),
):
    return issue_service.update_issue_status(db, issue_id=issue_id, payload=payload)
