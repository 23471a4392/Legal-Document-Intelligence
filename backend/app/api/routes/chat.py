import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import ChatMessage, Document, User
from app.services.ai_service import (
    AIConfigurationError,
    AIProviderError,
    chat_with_document_content,
    resolve_ai_credentials,
)

router = APIRouter(prefix="/api/chat", tags=["Document Chat"])


class ChatRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def validate_question(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty.")
        return cleaned


def _serialize_message(msg: ChatMessage) -> dict:
    return {
        "id": msg.id,
        "role": msg.role,
        "content": msg.content,
        "page_references": json.loads(msg.page_references_json or "[]"),
        "follow_up_questions": json.loads(msg.follow_up_questions_json or "[]"),
        "created_at": msg.created_at.isoformat(),
    }


@router.get("/{doc_id}")
def get_chat_history(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.document_id == doc_id, ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return {"messages": [_serialize_message(m) for m in messages]}


@router.post("/{doc_id}")
async def send_chat_message(
    doc_id: str,
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    try:
        provider, api_key, model = resolve_ai_credentials(current_user)
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "AI_KEY_REQUIRED", "message": str(exc)},
        )

    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.document_id == doc_id, ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in history_rows]

    try:
        ai_reply = await chat_with_document_content(
            full_text=doc.extracted_text,
            filename=doc.original_filename,
            history=history,
            question=payload.question,
            provider=provider,
            api_key=api_key,
            model=model,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    user_msg = ChatMessage(
        document_id=doc_id,
        user_id=current_user.id,
        role="user",
        content=payload.question,
    )
    assistant_msg = ChatMessage(
        document_id=doc_id,
        user_id=current_user.id,
        role="assistant",
        content=ai_reply.get("answer", ""),
        page_references_json=json.dumps(ai_reply.get("page_references", [])),
        follow_up_questions_json=json.dumps(ai_reply.get("follow_up_questions", [])),
    )
    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return {
        "user_message": _serialize_message(user_msg),
        "assistant_message": _serialize_message(assistant_msg),
    }


@router.delete("/{doc_id}")
def clear_chat_history(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    db.query(ChatMessage).filter(
        ChatMessage.document_id == doc_id, ChatMessage.user_id == current_user.id
    ).delete()
    db.commit()
    return {"message": "Conversation cleared."}
