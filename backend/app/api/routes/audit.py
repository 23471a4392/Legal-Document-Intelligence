import csv
import io
import json
import secrets
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import ActivityLog, User, WebhookSubscription
from app.services.activity_service import log_activity

router = APIRouter(tags=["Audit & Webhooks"])

ALLOWED_EVENTS = {
    "document.uploaded",
    "analysis.completed",
    "high_risk.detected",
    "document.deleted",
    "playbook.evaluated",
}


class WebhookCreateRequest(BaseModel):
    name: str
    target_url: str
    event_types: List[str] = ["analysis.completed"]

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Webhook name must be at least 2 characters.")
        return cleaned

    @field_validator("target_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        cleaned = v.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("Webhook target_url must start with http:// or https://.")
        return cleaned

    @field_validator("event_types")
    @classmethod
    def validate_events(cls, v: List[str]) -> List[str]:
        if not v:
            raise ValueError("At least one event type is required.")
        invalid = [ev for ev in v if ev not in ALLOWED_EVENTS]
        if invalid:
            raise ValueError(f"Unsupported event types: {', '.join(invalid)}")
        return list(dict.fromkeys(v))


class WebhookToggleRequest(BaseModel):
    is_active: bool


def _serialize_webhook(hook: WebhookSubscription, reveal_secret: bool = False) -> dict:
    masked = f"{hook.secret_token[:6]}...{hook.secret_token[-4:]}"
    return {
        "id": hook.id,
        "name": hook.name,
        "target_url": hook.target_url,
        "event_types": json.loads(hook.event_types_json or "[]"),
        "secret_preview": hook.secret_token if reveal_secret else masked,
        "is_active": hook.is_active,
        "created_at": hook.created_at.isoformat(),
    }


@router.get("/api/audit/logs")
def get_audit_logs(
    action: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(ActivityLog).filter(ActivityLog.user_id == current_user.id)
    if action and action != "All":
        query = query.filter(ActivityLog.action == action)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (ActivityLog.target_name.ilike(pattern)) | (ActivityLog.details.ilike(pattern))
        )

    total = query.count()
    rows = query.order_by(ActivityLog.created_at.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "logs": [
            {
                "id": row.id,
                "action": row.action,
                "target_name": row.target_name,
                "details": row.details,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ],
    }


@router.get("/api/audit/export")
def export_audit_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == current_user.id)
        .order_by(ActivityLog.created_at.desc())
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Timestamp (UTC)", "Action", "Target", "Details"])
    for r in rows:
        writer.writerow([r.created_at.isoformat(), r.action, r.target_name, r.details])

    return Response(
        content=buf.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="legallens_audit_log.csv"'},
    )


@router.get("/api/webhooks")
def list_webhooks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hooks = (
        db.query(WebhookSubscription)
        .filter(WebhookSubscription.user_id == current_user.id)
        .order_by(WebhookSubscription.created_at.desc())
        .all()
    )
    return {"webhooks": [_serialize_webhook(h) for h in hooks]}


@router.post("/api/webhooks", status_code=201)
def create_webhook(
    payload: WebhookCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    secret = f"llwh_{secrets.token_hex(24)}"
    hook = WebhookSubscription(
        user_id=current_user.id,
        name=payload.name,
        target_url=payload.target_url,
        event_types_json=json.dumps(payload.event_types),
        secret_token=secret,
        is_active=True,
    )
    db.add(hook)
    db.commit()
    db.refresh(hook)

    log_activity(db, current_user.id, "Webhook Created", hook.name, hook.target_url)
    return {"webhook": _serialize_webhook(hook, reveal_secret=True)}


@router.patch("/api/webhooks/{webhook_id}")
def toggle_webhook(
    webhook_id: str,
    payload: WebhookToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hook = (
        db.query(WebhookSubscription)
        .filter(WebhookSubscription.id == webhook_id, WebhookSubscription.user_id == current_user.id)
        .first()
    )
    if not hook:
        raise HTTPException(status_code=404, detail="Webhook subscription not found.")
    hook.is_active = payload.is_active
    db.commit()
    db.refresh(hook)
    return {"webhook": _serialize_webhook(hook)}


@router.delete("/api/webhooks/{webhook_id}")
def delete_webhook(
    webhook_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hook = (
        db.query(WebhookSubscription)
        .filter(WebhookSubscription.id == webhook_id, WebhookSubscription.user_id == current_user.id)
        .first()
    )
    if not hook:
        raise HTTPException(status_code=404, detail="Webhook subscription not found.")
    name = hook.name
    db.delete(hook)
    db.commit()
    log_activity(db, current_user.id, "Webhook Deleted", name)
    return {"message": f"Webhook '{name}' deleted."}
