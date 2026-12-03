from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Category, Department, Team
from app.schemas import CategoryRead, DepartmentRead, TeamRead

router = APIRouter()


@router.get("/departments", response_model=list[DepartmentRead], summary="Belediye birimlerini listele")
def get_departments(db: Session = Depends(get_db)) -> list[Department]:
    return list(db.scalars(select(Department).order_by(Department.id)).all())


@router.get("/categories", response_model=list[CategoryRead], summary="Sorun kategorilerini listele")
def get_categories(db: Session = Depends(get_db)) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.base_urgency.desc())).all())


@router.get("/teams", response_model=list[TeamRead], summary="Saha ekiplerini listele")
def get_teams(db: Session = Depends(get_db)) -> list[Team]:
    return list(db.scalars(select(Team).order_by(Team.id)).all())
