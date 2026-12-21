import platform
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import User
from app.services.pdf_service import _configure_tesseract

router = APIRouter(prefix="/api/system", tags=["System Diagnostics"])


@router.get("/diagnostics")
def get_system_diagnostics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    ocr_available = _configure_tesseract()

    return {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "python_version": platform.python_version(),
        "database_connected": db_ok,
        "database_dialect": db.bind.dialect.name if db.bind else "unknown",
        "ocr_tesseract_available": ocr_available,
        "max_upload_mb": settings.MAX_FILE_SIZE_MB,
        "ai_providers": {
            "active_user_provider": current_user.ai_provider,
            "gemini_env_configured": bool(settings.GEMINI_API_KEY),
            "openai_env_configured": bool(settings.OPENAI_API_KEY),
            "user_key_configured": bool(current_user.ai_api_key_encrypted),
        },
    }
