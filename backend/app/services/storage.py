import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import Settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".heic"}


async def save_upload_photo(photo: UploadFile | None, settings: Settings) -> str | None:
    """Yüklenen fotoğrafı boyut ve uzantı kontrolü yaparak yerel diske kaydeder."""
    if photo is None or not photo.filename:
        return None

    ext = Path(photo.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Desteklenmeyen dosya uzantısı ({ext}). İzin verilenler: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    content = await photo.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Dosya boyutu {settings.max_upload_size_mb} MB sınırını aşıyor.",
        )

    settings.upload_path.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = settings.upload_path / stored_name
    dest.write_bytes(content)

    return f"/uploads/{stored_name}"
