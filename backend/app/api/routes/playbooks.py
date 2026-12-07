from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import Document, User
from app.services.activity_service import log_activity
from app.services.playbook_service import evaluate_document_against_playbook, list_playbooks

router = APIRouter(prefix="/api/playbooks", tags=["Compliance Playbooks"])


class PlaybookEvaluateRequest(BaseModel):
    document_id: str
    playbook_id: str


@router.get("")
def get_playbooks(current_user: User = Depends(get_current_user)):
    return {"playbooks": list_playbooks()}


@router.post("/evaluate")
def evaluate_playbook(
    payload: PlaybookEvaluateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(Document)
        .filter(Document.id == payload.document_id, Document.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    try:
        evaluation = evaluate_document_against_playbook(doc, payload.playbook_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    log_activity(
        db,
        current_user.id,
        "Playbook Evaluated",
        doc.original_filename,
        f"{evaluation['playbook_name']} — Score: {evaluation['compliance_score']}%",
    )
    return {"evaluation": evaluation}
