import json
import os
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import Analysis, Document, User
from app.services.activity_service import log_activity
from app.services.demo_service import build_demo_contract_pdf_bytes, get_demo_analysis_payload
from app.services.pdf_service import PDFProcessingError, validate_and_extract_pdf
from app.services.search_service import search_document_intelligence

router = APIRouter(prefix="/api/documents", tags=["Documents"])


def _serialize_document(doc: Document, include_text: bool = False) -> dict:
    analysis = doc.analysis
    data = {
        "id": doc.id,
        "filename": doc.original_filename,
        "file_size": doc.file_size,
        "page_count": doc.page_count,
        "category": analysis.document_category if analysis else doc.category,
        "status": doc.status,
        "is_ocr": doc.is_ocr,
        "is_demo": doc.is_demo,
        "error_message": doc.error_message,
        "created_at": doc.created_at.isoformat(),
        "analysis_id": analysis.id if analysis else None,
        "overall_risk_score": analysis.overall_risk_score if analysis else None,
        "risk_level": analysis.risk_level if analysis else None,
    }
    if include_text:
        data["pages"] = json.loads(doc.pages_json or "[]")
        data["extracted_text"] = doc.extracted_text
    return data


@router.post("/upload")
async def upload_documents(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    user_dir = os.path.join(settings.UPLOAD_DIR, current_user.id)
    os.makedirs(user_dir, exist_ok=True)

    results = []
    errors = []

    for upload in files:
        safe_name = os.path.basename(upload.filename or "document.pdf")
        if not safe_name.lower().endswith(".pdf"):
            errors.append({"filename": safe_name, "error": "Only PDF files (.pdf) are supported."})
            continue

        file_bytes = await upload.read()
        if len(file_bytes) > settings.max_file_size_bytes:
            errors.append({
                "filename": safe_name,
                "error": f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB.",
            })
            continue

        try:
            extracted = validate_and_extract_pdf(file_bytes, safe_name)
        except PDFProcessingError as exc:
            errors.append({"filename": safe_name, "error": exc.message, "code": exc.code})
            continue

        doc_id = str(uuid.uuid4())
        stored_filename = f"{doc_id}.pdf"
        file_path = os.path.join(user_dir, stored_filename)
        with open(file_path, "wb") as f:
            f.write(file_bytes)

        doc = Document(
            id=doc_id,
            user_id=current_user.id,
            filename=stored_filename,
            original_filename=safe_name,
            file_size=len(file_bytes),
            page_count=extracted.page_count,
            status="extracted",
            is_ocr=extracted.is_ocr,
            is_demo=False,
            extracted_text=extracted.full_text,
            pages_json=json.dumps(extracted.pages),
            file_path=file_path,
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        log_activity(
            db,
            current_user.id,
            "Document Uploaded",
            safe_name,
            f"{extracted.page_count} pages ({'OCR' if extracted.is_ocr else 'Text PDF'})",
        )
        results.append(_serialize_document(doc))

    if not results and errors:
        raise HTTPException(status_code=400, detail=errors[0]["error"])

    return {"uploaded": results, "errors": errors}


@router.post("/demo")
def create_demo_document(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create an explicitly labeled Demo Mode sample document & analysis."""
    user_dir = os.path.join(settings.UPLOAD_DIR, current_user.id)
    os.makedirs(user_dir, exist_ok=True)

    pdf_bytes = build_demo_contract_pdf_bytes()
    extracted = validate_and_extract_pdf(pdf_bytes, "Demo_Master_Services_Agreement.pdf")

    doc_id = str(uuid.uuid4())
    stored_filename = f"{doc_id}.pdf"
    file_path = os.path.join(user_dir, stored_filename)
    with open(file_path, "wb") as f:
        f.write(pdf_bytes)

    doc = Document(
        id=doc_id,
        user_id=current_user.id,
        filename=stored_filename,
        original_filename="Demo_Master_Services_Agreement.pdf",
        file_size=len(pdf_bytes),
        page_count=extracted.page_count,
        category="Master Services Agreement",
        status="analyzed",
        is_ocr=False,
        is_demo=True,
        extracted_text=extracted.full_text,
        pages_json=json.dumps(extracted.pages),
        file_path=file_path,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    demo_data = get_demo_analysis_payload()
    analysis = Analysis(
        document_id=doc.id,
        user_id=current_user.id,
        provider_used="demo-mode",
        model_used="sample-precomputed",
        executive_summary=demo_data["executive_summary"],
        document_category=demo_data["document_category"],
        overall_risk_score=demo_data["overall_risk_score"],
        risk_level=demo_data["risk_level"],
        review_priority=demo_data["review_priority"],
        parties_json=json.dumps(demo_data["parties"]),
        dates_deadlines_json=json.dumps(demo_data["dates_and_deadlines"]),
        clauses_json=json.dumps(demo_data["clauses"]),
        missing_clauses_json=json.dumps(demo_data["missing_clauses"]),
        unusual_conditions_json=json.dumps(demo_data["unusual_conditions"]),
        risk_distribution_json=json.dumps(demo_data["risk_distribution"]),
        recommendations_json=json.dumps(demo_data["recommendations"]),
    )
    db.add(analysis)
    db.commit()

    log_activity(
        db,
        current_user.id,
        "Demo Sample Loaded",
        doc.original_filename,
        "Explicitly labeled Demo Mode sample document",
    )
    db.refresh(doc)
    return {"document": _serialize_document(doc)}


@router.get("")
def list_documents(
    search: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )

    filtered = []
    for doc in docs:
        if search and search.lower() not in doc.original_filename.lower():
            continue
        if risk_level and risk_level != "All":
            doc_risk = doc.analysis.risk_level if doc.analysis else "Unanalyzed"
            if doc_risk.lower() != risk_level.lower():
                continue
        if date_from:
            try:
                dt_from = datetime.fromisoformat(date_from).date()
                if doc.created_at.date() < dt_from:
                    continue
            except ValueError:
                pass
        if date_to:
            try:
                dt_to = datetime.fromisoformat(date_to).date()
                if doc.created_at.date() > dt_to:
                    continue
            except ValueError:
                pass
        filtered.append(_serialize_document(doc))

    return {"documents": filtered}


@router.get("/{doc_id}")
def get_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"document": _serialize_document(doc, include_text=True)}


@router.get("/{doc_id}/search")
def search_document(
    doc_id: str,
    q: str = Query(default="", max_length=200),
    risk_level: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return search_document_intelligence(doc, query=q, risk_level=risk_level, category=category)


@router.get("/{doc_id}/file")
def get_document_file(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not os.path.isfile(doc.file_path):
        raise HTTPException(status_code=404, detail="Stored PDF file is missing from disk.")
    return FileResponse(doc.file_path, media_type="application/pdf", filename=doc.original_filename)


@router.delete("/{doc_id}")
def delete_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    filename = doc.original_filename
    if doc.file_path and os.path.isfile(doc.file_path):
        try:
            os.remove(doc.file_path)
        except OSError:
            pass

    db.delete(doc)
    db.commit()
    log_activity(db, current_user.id, "Document Deleted", filename)
    return {"message": f"Document '{filename}' permanently deleted."}
