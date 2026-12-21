from collections import Counter
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import ClauseAnnotation, Document, User
from app.services.activity_service import log_activity

router = APIRouter(prefix="/api/annotations", tags=["Clause Annotations"])

ALLOWED_REVIEW_STATUSES = {"pending", "approved", "flagged", "escalated"}


class AnnotationUpsertRequest(BaseModel):
    clause_index: int
    clause_title: str
    status: str = "pending"
    note: str = ""

    @field_validator("clause_index")
    @classmethod
    def validate_index(cls, v: int) -> int:
        if v < 0:
            raise ValueError("clause_index must be non-negative.")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if cleaned not in ALLOWED_REVIEW_STATUSES:
            raise ValueError(f"status must be one of: {', '.join(sorted(ALLOWED_REVIEW_STATUSES))}")
        return cleaned


def _serialize(a: ClauseAnnotation) -> dict:
    return {
        "id": a.id,
        "document_id": a.document_id,
        "clause_index": a.clause_index,
        "clause_title": a.clause_title,
        "status": a.status,
        "note": a.note,
        "updated_at": a.updated_at.isoformat(),
    }


@router.get("/{doc_id}")
def list_annotations(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    rows = (
        db.query(ClauseAnnotation)
        .filter(ClauseAnnotation.document_id == doc_id, ClauseAnnotation.user_id == current_user.id)
        .order_by(ClauseAnnotation.clause_index.asc())
        .all()
    )
    counts = Counter(r.status for r in rows)
    return {
        "annotations": [_serialize(r) for r in rows],
        "summary": {
            "total": len(rows),
            "pending": counts.get("pending", 0),
            "approved": counts.get("approved", 0),
            "flagged": counts.get("flagged", 0),
            "escalated": counts.get("escalated", 0),
        },
    }


@router.post("/{doc_id}")
def upsert_annotation(
    doc_id: str,
    payload: AnnotationUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    existing = (
        db.query(ClauseAnnotation)
        .filter(
            ClauseAnnotation.document_id == doc_id,
            ClauseAnnotation.user_id == current_user.id,
            ClauseAnnotation.clause_index == payload.clause_index,
        )
        .first()
    )

    if existing:
        existing.clause_title = payload.clause_title.strip()
        existing.status = payload.status
        existing.note = payload.note.strip()
        db.commit()
        db.refresh(existing)
        row = existing
    else:
        row = ClauseAnnotation(
            document_id=doc_id,
            user_id=current_user.id,
            clause_index=payload.clause_index,
            clause_title=payload.clause_title.strip(),
            status=payload.status,
            note=payload.note.strip(),
        )
        db.add(row)
        db.commit()
        db.refresh(row)

    log_activity(
        db,
        current_user.id,
        "Clause Reviewed",
        doc.original_filename,
        f"Clause #{payload.clause_index} marked '{payload.status}'",
    )
    return {"annotation": _serialize(row)}


@router.delete("/{doc_id}/{annotation_id}")
def delete_annotation(
    doc_id: str,
    annotation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(ClauseAnnotation)
        .filter(
            ClauseAnnotation.id == annotation_id,
            ClauseAnnotation.document_id == doc_id,
            ClauseAnnotation.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Annotation not found.")
    db.delete(row)
    db.commit()
    return {"message": "Annotation removed."}
