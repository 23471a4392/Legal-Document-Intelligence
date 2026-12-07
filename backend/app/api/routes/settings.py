import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.core.security import (
    decrypt_api_key,
    encrypt_api_key,
    get_current_user,
    mask_api_key,
)
from app.db.database import get_db
from app.db.models import Document, User
from app.services.activity_service import log_activity

router = APIRouter(prefix="/api/settings", tags=["Settings"])


class SettingsUpdateRequest(BaseModel):
    theme_preference: Optional[str] = None
    ai_provider: Optional[str] = None
    ai_api_key: Optional[str] = None
    clear_api_key: Optional[bool] = False
    retention_days: Optional[int] = None

    @field_validator("theme_preference")
    @classmethod
    def validate_theme(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in ("dark", "light"):
            raise ValueError("Theme must be 'dark' or 'light'.")
        return v

    @field_validator("ai_provider")
    @classmethod
    def validate_provider(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in ("gemini", "openai"):
            raise ValueError("AI provider must be 'gemini' or 'openai'.")
        return v

    @field_validator("retention_days")
    @classmethod
    def validate_retention(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and (v < 1 or v > 3650):
            raise ValueError("Retention days must be between 1 and 3650.")
        return v


def _build_settings_response(user: User) -> dict:
    user_key = decrypt_api_key(user.ai_api_key_encrypted)
    env_gemini = bool(app_settings.GEMINI_API_KEY)
    env_openai = bool(app_settings.OPENAI_API_KEY)

    active_provider = user.ai_provider or app_settings.AI_PROVIDER
    has_active_key = bool(user_key) or (
        env_openai if active_provider == "openai" else env_gemini
    )

    return {
        "theme_preference": user.theme_preference,
        "ai_provider": active_provider,
        "has_user_api_key": bool(user_key),
        "masked_user_api_key": mask_api_key(user_key) if user_key else "",
        "env_gemini_configured": env_gemini,
        "env_openai_configured": env_openai,
        "ai_ready": has_active_key,
        "retention_days": user.retention_days,
        "privacy_info": {
            "storage_isolation": "Private per-user directory with authenticated access only (no public URLs).",
            "key_security": "User API keys are encrypted at rest using Fernet symmetric encryption.",
            "legal_disclaimer": "LegalLens provides AI-assisted document understanding, not legal advice or a substitute for a qualified lawyer.",
        },
    }


@router.get("")
def get_settings(current_user: User = Depends(get_current_user)):
    return {"settings": _build_settings_response(current_user)}


@router.put("")
def update_settings(
    payload: SettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.theme_preference is not None:
        current_user.theme_preference = payload.theme_preference
    if payload.ai_provider is not None:
        current_user.ai_provider = payload.ai_provider
    if payload.clear_api_key:
        current_user.ai_api_key_encrypted = ""
    elif payload.ai_api_key is not None and payload.ai_api_key.strip():
        current_user.ai_api_key_encrypted = encrypt_api_key(payload.ai_api_key.strip())
    if payload.retention_days is not None:
        current_user.retention_days = payload.retention_days

    db.commit()
    db.refresh(current_user)
    log_activity(db, current_user.id, "Settings Updated", f"Provider: {current_user.ai_provider}")
    return {"settings": _build_settings_response(current_user)}


@router.post("/purge-expired")
def purge_expired_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cutoff = datetime.now(timezone.utc) - timedelta(days=current_user.retention_days)
    docs = db.query(Document).filter(Document.user_id == current_user.id).all()
    deleted_count = 0
    for doc in docs:
        created = doc.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        if created < cutoff:
            if doc.file_path and os.path.isfile(doc.file_path):
                try:
                    os.remove(doc.file_path)
                except OSError:
                    pass
            db.delete(doc)
            deleted_count += 1
    db.commit()
    log_activity(db, current_user.id, "Retention Purge", f"{deleted_count} document(s) removed")
    return {"deleted_count": deleted_count}


@router.delete("/all-documents")
def delete_all_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = db.query(Document).filter(Document.user_id == current_user.id).all()
    count = len(docs)
    for doc in docs:
        if doc.file_path and os.path.isfile(doc.file_path):
            try:
                os.remove(doc.file_path)
            except OSError:
                pass
        db.delete(doc)
    db.commit()
    log_activity(db, current_user.id, "All Documents Deleted", f"{count} document(s) purged")
    return {"deleted_count": count}
