from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import api_router, health
from app.core.config import Settings, get_settings
from app.db.seed import seed_initial_data
from app.db.session import get_engine, get_session_factory
from app.models import Base

settings = get_settings()
STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Başlangıçta tabloları ve başlangıç verilerini (idempotent) hazırlar."""
    settings_provider = application.dependency_overrides.get(get_settings, get_settings)
    active_settings = settings_provider()

    active_engine = get_engine(active_settings.database_url)
    Base.metadata.create_all(bind=active_engine)
    active_settings.upload_path.mkdir(parents=True, exist_ok=True)

    session_factory = get_session_factory(active_settings.database_url)
    with session_factory() as db:
        seed_initial_data(db)

    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="KentGözü belediye altyapı ve çevre sorunları bildirim ve önceliklendirme API'si",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(health.router)
app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", include_in_schema=False)
def serve_frontend() -> FileResponse:
    """Ana web arayüzünü (Vatandaş Bildirim + Belediye Yönetim Paneli) sunar."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/uploads/{filename}", include_in_schema=False)
def serve_uploaded_photo(
    filename: str,
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    """Yüklenen bildirim fotoğraflarını güvenli şekilde sunar."""
    if Path(filename).name != filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz dosya adı.")

    file_path = settings.upload_path / filename
    if not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fotoğraf bulunamadı.")

    return FileResponse(file_path)
