from fastapi import APIRouter

from app.api.routes import health, issues, reference

api_router = APIRouter()
api_router.include_router(reference.router, tags=["Referans Veriler"])
api_router.include_router(issues.router, tags=["Bildirimler ve Olaylar"])

__all__ = ["api_router", "health"]
