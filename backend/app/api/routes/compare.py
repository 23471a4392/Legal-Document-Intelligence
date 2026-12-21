import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import Comparison, Document, User
from app.services.activity_service import log_activity
from app.services.ai_service import (
    AIConfigurationError,
    AIProviderError,
    compare_two_documents,
    resolve_ai_credentials,
)

router = APIRouter(prefix="/api/compare", tags=["Document Comparison"])


class CompareRequest(BaseModel):
    doc_a_id: str
    doc_b_id: str


@router.post("")
async def compare_documents(
    payload: CompareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.doc_a_id == payload.doc_b_id:
        raise HTTPException(status_code=400, detail="Please select two different documents to compare.")

    doc_a = db.query(Document).filter(Document.id == payload.doc_a_id, Document.user_id == current_user.id).first()
    doc_b = db.query(Document).filter(Document.id == payload.doc_b_id, Document.user_id == current_user.id).first()
    if not doc_a or not doc_b:
        raise HTTPException(status_code=404, detail="One or both selected documents were not found.")

    try:
        provider, api_key, model = resolve_ai_credentials(current_user)
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "AI_KEY_REQUIRED", "message": str(exc)},
        )

    try:
        result = await compare_two_documents(
            doc_a_name=doc_a.original_filename,
            doc_a_text=doc_a.extracted_text,
            doc_b_name=doc_b.original_filename,
            doc_b_text=doc_b.extracted_text,
            provider=provider,
            api_key=api_key,
            model=model,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    comp = Comparison(
        user_id=current_user.id,
        doc_a_id=doc_a.id,
        doc_b_id=doc_b.id,
        doc_a_name=doc_a.original_filename,
        doc_b_name=doc_b.original_filename,
        provider_used=provider,
        result_json=json.dumps(result),
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)

    log_activity(
        db,
        current_user.id,
        "Documents Compared",
        f"{doc_a.original_filename} vs {doc_b.original_filename}",
        f"Provider: {provider}",
    )

    return {
        "comparison": {
            "id": comp.id,
            "doc_a_id": comp.doc_a_id,
            "doc_b_id": comp.doc_b_id,
            "doc_a_name": comp.doc_a_name,
            "doc_b_name": comp.doc_b_name,
            "provider_used": comp.provider_used,
            "result": result,
            "created_at": comp.created_at.isoformat(),
        }
    }


@router.get("")
def list_comparisons(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Comparison)
        .filter(Comparison.user_id == current_user.id)
        .order_by(Comparison.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "comparisons": [
            {
                "id": r.id,
                "doc_a_id": r.doc_a_id,
                "doc_b_id": r.doc_b_id,
                "doc_a_name": r.doc_a_name,
                "doc_b_name": r.doc_b_name,
                "provider_used": r.provider_used,
                "result": json.loads(r.result_json or "{}"),
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }
