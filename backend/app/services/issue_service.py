import secrets
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.models import Category, Issue, IssueHistory, IssueStatus, Report, Team
from app.schemas import IssueStatusUpdate, ReportSubmissionResponse
from app.services.classifier import classify_report
from app.services.dedup import find_duplicate_issue
from app.services.priority import calculate_priority, urgency_level_from_score


def _generate_tracking_code(db: Session) -> str:
    """Benzersiz KG-XXXXXX formatında takip kodu üretir."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    for _ in range(10):
        suffix = "".join(secrets.choice(alphabet) for _ in range(6))
        code = f"KG-{suffix}"
        exists = db.scalar(select(Issue.id).where(Issue.tracking_code == code))
        if exists is None:
            return code
    raise RuntimeError("Benzersiz takip kodu üretilemedi.")


def submit_report(
    db: Session,
    *,
    latitude: float,
    longitude: float,
    description: str | None,
    address_text: str | None,
    photo_path: str | None,
    category_hint: str | None,
    user_id: int | None,
    settings: Settings,
) -> ReportSubmissionResponse:
    """Yeni bildirim alır; sınıflandırır, mükerrer kontrolü yapar ve öncelik puanını hesaplar."""
    classification = classify_report(
        description,
        category_hint=category_hint,
        has_photo=photo_path is not None,
    )

    category = db.scalar(select(Category).where(Category.code == classification.category_code))
    radius_m = category.dedup_radius_m if category else settings.default_dedup_radius_m

    existing_issue = find_duplicate_issue(
        db,
        category_id=category.id if category else None,
        latitude=latitude,
        longitude=longitude,
        radius_m=radius_m,
        lookback_days=settings.dedup_lookback_days,
    )

    if existing_issue is not None:
        merged = True
        issue = existing_issue
        old_priority = issue.priority_score
        issue.report_count += 1
        issue.ai_urgency = max(issue.ai_urgency, classification.urgency_score)

        breakdown = calculate_priority(
            db,
            ai_urgency=issue.ai_urgency,
            report_count=issue.report_count,
            latitude=issue.latitude,
            longitude=issue.longitude,
            created_at=issue.created_at,
        )
        issue.priority_score = breakdown.total_score
        issue.updated_at = datetime.now(timezone.utc)

        db.add(
            IssueHistory(
                issue=issue,
                user_id=user_id,
                old_status=issue.status,
                new_status=issue.status,
                old_priority=old_priority,
                new_priority=issue.priority_score,
                note=f"Mükerrer bildirim eklendi (toplam {issue.report_count} bildirim).",
            )
        )
    else:
        merged = False
        needs_manual = (
            not classification.is_valid_report
            or classification.confidence < 0.6
            or classification.category_code == "OTHER"
        )
        initial_status = (
            IssueStatus.REJECTED
            if not classification.is_valid_report
            else (IssueStatus.MANUAL_REVIEW if needs_manual else IssueStatus.OPEN)
        )

        breakdown = calculate_priority(
            db,
            ai_urgency=classification.urgency_score,
            report_count=1,
            latitude=latitude,
            longitude=longitude,
        )

        issue = Issue(
            tracking_code=_generate_tracking_code(db),
            category_id=category.id if category else None,
            department_id=category.department_id if category else None,
            latitude=latitude,
            longitude=longitude,
            address_text=address_text,
            title=classification.title,
            ai_summary=classification.summary,
            ai_urgency=classification.urgency_score,
            priority_score=breakdown.total_score,
            report_count=1,
            status=initial_status,
        )
        db.add(issue)
        db.flush()

        db.add(
            IssueHistory(
                issue=issue,
                user_id=user_id,
                old_status=None,
                new_status=initial_status,
                old_priority=None,
                new_priority=issue.priority_score,
                note="İlk bildirim ile olay oluşturuldu.",
            )
        )

    report = Report(
        issue_id=issue.id,
        user_id=user_id,
        photo_path=photo_path,
        description=description,
        latitude=latitude,
        longitude=longitude,
        ai_raw=classification.model_dump(),
        ai_confidence=classification.confidence,
    )
    db.add(report)
    db.commit()
    db.refresh(issue)
    db.refresh(report)

    return ReportSubmissionResponse(
        merged=merged,
        report=report,
        issue=attach_priority_level(issue),
        classification=classification,
        priority_breakdown=breakdown,
    )


def attach_priority_level(issue: Issue) -> Issue:
    """Serileştirme öncesi Issue nesnesine dinamik öncelik seviyesi ekler."""
    setattr(issue, "priority_level", urgency_level_from_score(issue.priority_score))
    return issue


def list_issues(
    db: Session,
    *,
    status_filter: IssueStatus | None = None,
    department_id: int | None = None,
    category_id: int | None = None,
    min_priority: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Issue]:
    """Olayları öncelik puanı yüksekten düşüğe sıralı listeler."""
    stmt = select(Issue)
    if status_filter is not None:
        stmt = stmt.where(Issue.status == status_filter)
    if department_id is not None:
        stmt = stmt.where(Issue.department_id == department_id)
    if category_id is not None:
        stmt = stmt.where(Issue.category_id == category_id)
    if min_priority is not None:
        stmt = stmt.where(Issue.priority_score >= min_priority)

    stmt = stmt.order_by(Issue.priority_score.desc(), Issue.created_at.desc()).offset(offset).limit(limit)
    issues = list(db.scalars(stmt).all())
    for item in issues:
        attach_priority_level(item)
    return issues


def get_issue_detail(db: Session, *, issue_id: int | None = None, tracking_code: str | None = None) -> Issue:
    """ID veya takip kodu ile olay detayını, bağlı bildirimleri ve durum/öncelik loglarını getirir."""
    stmt = select(Issue).options(selectinload(Issue.reports), selectinload(Issue.history))
    if issue_id is not None:
        stmt = stmt.where(Issue.id == issue_id)
    elif tracking_code is not None:
        stmt = stmt.where(Issue.tracking_code == tracking_code.upper())
    else:
        raise ValueError("issue_id veya tracking_code verilmelidir.")

    issue = db.scalar(stmt)
    if issue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Olay bulunamadı.")
    return attach_priority_level(issue)


def update_issue_status(
    db: Session,
    *,
    issue_id: int,
    payload: IssueStatusUpdate,
    user_id: int | None = None,
) -> Issue:
    """Olay durumunu, ekip atamasını veya aciliyet puanını günceller ve log kaydı düşer."""
    issue = get_issue_detail(db, issue_id=issue_id)

    old_status = issue.status
    old_priority = issue.priority_score

    if payload.team_id is not None:
        team = db.get(Team, payload.team_id)
        if team is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ekip bulunamadı.")
        issue.team_id = team.id
        if payload.status is None and issue.status in (IssueStatus.OPEN, IssueStatus.MANUAL_REVIEW):
            issue.status = IssueStatus.ASSIGNED

    if payload.status is not None:
        issue.status = payload.status
        if payload.status == IssueStatus.RESOLVED:
            issue.resolved_at = datetime.now(timezone.utc)

    if payload.ai_urgency is not None:
        issue.ai_urgency = payload.ai_urgency
        breakdown = calculate_priority(
            db,
            ai_urgency=issue.ai_urgency,
            report_count=issue.report_count,
            latitude=issue.latitude,
            longitude=issue.longitude,
            created_at=issue.created_at,
        )
        issue.priority_score = breakdown.total_score

    if (
        old_status != issue.status
        or old_priority != issue.priority_score
        or payload.team_id is not None
        or payload.note
    ):
        db.add(
            IssueHistory(
                issue_id=issue.id,
                user_id=user_id,
                old_status=old_status,
                new_status=issue.status,
                old_priority=old_priority,
                new_priority=issue.priority_score,
                note=payload.note,
            )
        )

    issue.updated_at = datetime.now(timezone.utc)
    db.commit()
    return get_issue_detail(db, issue_id=issue.id)
