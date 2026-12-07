from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import Document, User
from app.services.report_service import generate_csv_report, generate_pdf_report

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/{doc_id}/pdf")
def download_pdf_report(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not doc.analysis:
        raise HTTPException(status_code=400, detail="Document must be analyzed before generating a report.")

    pdf_bytes = generate_pdf_report(doc, doc.analysis)
    safe_base = doc.original_filename.rsplit(".", 1)[0]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_base}_LegalLens_Report.pdf"'},
    )


@router.get("/{doc_id}/csv")
def download_csv_report(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not doc.analysis:
        raise HTTPException(status_code=400, detail="Document must be analyzed before generating a report.")

    csv_bytes = generate_csv_report(doc, doc.analysis)
    safe_base = doc.original_filename.rsplit(".", 1)[0]
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_base}_LegalLens_Report.csv"'},
    )
