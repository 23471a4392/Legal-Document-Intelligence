import re
from collections import Counter
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import Document, DocumentTag, User
from app.services.activity_service import log_activity

router = APIRouter(prefix="/api/tags", tags=["Document Tags"])


class TagCreateRequest(BaseModel):
    tag_name: str
    color_hex: str = "#C8A45D"

    @field_validator("tag_name")
    @classmethod
    def validate_tag(cls, v: str) -> str:
        cleaned = re.sub(r"\s+", "-", v.strip().lower())
        if len(cleaned) < 2 or len(cleaned) > 40:
            raise ValueError("Tag name must be between 2 and 40 characters.")
        return cleaned

    @field_validator("color_hex")
    @classmethod
    def validate_color(cls, v: str) -> str:
        if not re.match(r"^#[0-9A-Fa-f]{6}$", v.strip()):
            raise ValueError("color_hex must be a 6-digit hex color like #C8A45D.")
        return v.strip().upper()


def _serialize_tag(t: DocumentTag) -> dict:
    return {
        "id": t.id,
        "document_id": t.document_id,
        "tag_name": t.tag_name,
        "color_hex": t.color_hex,
        "created_at": t.created_at.isoformat(),
    }


@router.get("")
def list_user_tags(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(DocumentTag).filter(DocumentTag.user_id == current_user.id).all()
    counts = Counter(r.tag_name for r in rows)
    colors = {r.tag_name: r.color_hex for r in rows}
    return {
        "tags": [
            {"tag_name": name, "count": count, "color_hex": colors[name]}
            for name, count in counts.most_common()
        ]
    }


@router.get("/document/{doc_id}")
def get_document_tags(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    rows = (
        db.query(DocumentTag)
        .filter(DocumentTag.document_id == doc_id, DocumentTag.user_id == current_user.id)
        .order_by(DocumentTag.created_at.asc())
        .all()
    )
    return {"tags": [_serialize_tag(r) for r in rows]}


@router.post("/document/{doc_id}", status_code=201)
def add_document_tag(
    doc_id: str,
    payload: TagCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    existing = (
        db.query(DocumentTag)
        .filter(
            DocumentTag.document_id == doc_id,
            DocumentTag.user_id == current_user.id,
            DocumentTag.tag_name == payload.tag_name,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail=f"Tag '{payload.tag_name}' is already applied.")

    tag = DocumentTag(
        document_id=doc_id,
        user_id=current_user.id,
        tag_name=payload.tag_name,
        color_hex=payload.color_hex,
    )
    db.add(tag)
    db.commit()
    db.refresh(tag)
    log_activity(db, current_user.id, "Tag Added", doc.original_filename, f"#{payload.tag_name}")
    return {"tag": _serialize_tag(tag)}


@router.delete("/document/{doc_id}/{tag_id}")
def remove_document_tag(
    doc_id: str,
    tag_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tag = (
        db.query(DocumentTag)
        .filter(
            DocumentTag.id == tag_id,
            DocumentTag.document_id == doc_id,
            DocumentTag.user_id == current_user.id,
        )
        .first()
    )
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found.")
    db.delete(tag)
    db.commit()
    return {"message": "Tag removed."}
