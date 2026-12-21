import json
from collections import Counter
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import ActivityLog, Analysis, Document, User
from app.services.activity_service import log_activity
from app.services.ai_service import (
    AIConfigurationError,
    AIProviderError,
    analyze_document_content,
    resolve_ai_credentials,
)

router = APIRouter(tags=["Analysis & Dashboard"])


def _serialize_analysis(analysis: Analysis, doc: Document) -> dict:
    return {
        "id": analysis.id,
        "document_id": analysis.document_id,
        "document_name": doc.original_filename,
        "is_demo": doc.is_demo,
        "page_count": doc.page_count,
        "provider_used": analysis.provider_used,
        "model_used": analysis.model_used,
        "executive_summary": analysis.executive_summary,
        "document_category": analysis.document_category,
        "overall_risk_score": analysis.overall_risk_score,
        "risk_level": analysis.risk_level,
        "review_priority": analysis.review_priority,
        "parties": json.loads(analysis.parties_json or "[]"),
        "dates_and_deadlines": json.loads(analysis.dates_deadlines_json or "[]"),
        "clauses": json.loads(analysis.clauses_json or "[]"),
        "missing_clauses": json.loads(analysis.missing_clauses_json or "[]"),
        "unusual_conditions": json.loads(analysis.unusual_conditions_json or "[]"),
        "risk_distribution": json.loads(analysis.risk_distribution_json or "{}"),
        "recommendations": json.loads(analysis.recommendations_json or "[]"),
        "created_at": analysis.created_at.isoformat(),
    }


@router.post("/api/analysis/{doc_id}")
async def run_document_analysis(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    if not doc.extracted_text.strip():
        raise HTTPException(status_code=400, detail="Document has no extracted text to analyze.")

    try:
        provider, api_key, model = resolve_ai_credentials(current_user)
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "AI_KEY_REQUIRED", "message": str(exc)},
        )

    doc.status = "analyzing"
    db.commit()

    try:
        ai_result = await analyze_document_content(
            full_text=doc.extracted_text,
            filename=doc.original_filename,
            provider=provider,
            api_key=api_key,
            model=model,
        )
    except AIProviderError as exc:
        doc.status = "error"
        doc.error_message = str(exc)
        db.commit()
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        doc.status = "error"
        doc.error_message = str(exc)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Unexpected analysis error: {exc}")

    # Replace existing analysis if re-analyzing
    existing = db.query(Analysis).filter(Analysis.document_id == doc.id).first()
    if existing:
        db.delete(existing)
        db.commit()

    score = int(max(0, min(100, ai_result.get("overall_risk_score", 0))))
    risk_level = ai_result.get("risk_level", "Informational")
    category = ai_result.get("document_category", "Legal Agreement")

    analysis = Analysis(
        document_id=doc.id,
        user_id=current_user.id,
        provider_used=provider,
        model_used=model,
        executive_summary=ai_result.get("executive_summary", ""),
        document_category=category,
        overall_risk_score=score,
        risk_level=risk_level,
        review_priority=ai_result.get("review_priority", "Standard Review"),
        parties_json=json.dumps(ai_result.get("parties", [])),
        dates_deadlines_json=json.dumps(ai_result.get("dates_and_deadlines", [])),
        clauses_json=json.dumps(ai_result.get("clauses", [])),
        missing_clauses_json=json.dumps(ai_result.get("missing_clauses", [])),
        unusual_conditions_json=json.dumps(ai_result.get("unusual_conditions", [])),
        risk_distribution_json=json.dumps(ai_result.get("risk_distribution", {})),
        recommendations_json=json.dumps(ai_result.get("recommendations", [])),
    )
    doc.status = "analyzed"
    doc.category = category
    doc.error_message = None
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    log_activity(
        db,
        current_user.id,
        "AI Analysis Completed",
        doc.original_filename,
        f"Risk Score: {score}/100 ({risk_level}) via {provider}",
    )

    return {"analysis": _serialize_analysis(analysis, doc)}


@router.get("/api/analysis/{doc_id}")
def get_document_analysis(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if not doc.analysis:
        raise HTTPException(status_code=404, detail="Document has not been analyzed yet.")
    return {"analysis": _serialize_analysis(doc.analysis, doc)}


@router.get("/api/dashboard/stats")
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )
    analyses = (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .all()
    )
    activities = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == current_user.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(10)
        .all()
    )

    risk_counts = Counter()
    category_counts = Counter()
    for a in analyses:
        risk_counts[a.risk_level] += 1
        category_counts[a.document_category] += 1

    high_risk_docs = risk_counts.get("Critical", 0) + risk_counts.get("High", 0)
    medium_risk_docs = risk_counts.get("Medium", 0)
    low_risk_docs = risk_counts.get("Low", 0) + risk_counts.get("Informational", 0)

    risk_distribution = [
        {"name": "Critical", "value": risk_counts.get("Critical", 0)},
        {"name": "High", "value": risk_counts.get("High", 0)},
        {"name": "Medium", "value": risk_counts.get("Medium", 0)},
        {"name": "Low", "value": risk_counts.get("Low", 0)},
        {"name": "Informational", "value": risk_counts.get("Informational", 0)},
    ]

    category_distribution = [
        {"name": k, "value": v} for k, v in category_counts.most_common(8)
    ]

    doc_map = {d.id: d for d in docs}
    recent_analyses = []
    for a in analyses[:6]:
        d = doc_map.get(a.document_id)
        if d:
            recent_analyses.append({
                "document_id": d.id,
                "filename": d.original_filename,
                "category": a.document_category,
                "overall_risk_score": a.overall_risk_score,
                "risk_level": a.risk_level,
                "is_demo": d.is_demo,
                "created_at": a.created_at.isoformat(),
            })

    return {
        "total_documents_uploaded": len(docs),
        "total_documents_analyzed": len(analyses),
        "high_risk_documents": high_risk_docs,
        "medium_risk_documents": medium_risk_docs,
        "low_risk_documents": low_risk_docs,
        "risk_distribution": risk_distribution,
        "category_distribution": category_distribution,
        "recent_analyses": recent_analyses,
        "recent_activity": [
            {
                "id": act.id,
                "action": act.action,
                "target_name": act.target_name,
                "details": act.details,
                "created_at": act.created_at.isoformat(),
            }
            for act in activities
        ],
    }
