import json
from typing import Optional

from app.db.models import Document


def _make_snippet(text: str, query_lower: str, radius: int = 90) -> str:
    idx = text.lower().find(query_lower)
    if idx == -1:
        return text[: radius * 2]
    start = max(0, idx - radius)
    end = min(len(text), idx + len(query_lower) + radius)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    return f"{prefix}{text[start:end].strip()}{suffix}"


def search_document_intelligence(
    document: Document,
    query: str = "",
    risk_level: Optional[str] = None,
    category: Optional[str] = None,
) -> dict:
    """Search extracted pages, analyzed clauses, and named entities within a document."""
    q = (query or "").strip()
    q_lower = q.lower()
    risk_filter = (risk_level or "").strip().lower()
    cat_filter = (category or "").strip().lower()

    page_matches = []
    if q_lower:
        pages = json.loads(document.pages_json or "[]")
        for page_obj in pages:
            page_text = str(page_obj.get("text", ""))
            if q_lower in page_text.lower():
                page_matches.append({
                    "page": page_obj.get("page"),
                    "snippet": _make_snippet(page_text, q_lower),
                })

    clause_matches = []
    party_matches = []
    date_matches = []

    analysis = document.analysis
    if analysis:
        clauses = json.loads(analysis.clauses_json or "[]")
        for clause in clauses:
            c_risk = str(clause.get("risk_level", "")).lower()
            c_cat = str(clause.get("category", "")).lower()
            if risk_filter and c_risk != risk_filter:
                continue
            if cat_filter and c_cat != cat_filter:
                continue
            if q_lower:
                haystack = " ".join([
                    str(clause.get("clause_title", "")),
                    str(clause.get("category", "")),
                    str(clause.get("explanation", "")),
                    str(clause.get("original_text", "")),
                ]).lower()
                if q_lower not in haystack:
                    continue
            clause_matches.append(clause)

        if q_lower:
            parties = json.loads(analysis.parties_json or "[]")
            for party in parties:
                p_str = f"{party.get('name', '')} {party.get('role', '')}".lower()
                if q_lower in p_str:
                    party_matches.append(party)

            dates = json.loads(analysis.dates_deadlines_json or "[]")
            for dt in dates:
                d_str = f"{dt.get('label', '')} {dt.get('date', '')} {dt.get('significance', '')}".lower()
                if q_lower in d_str:
                    date_matches.append(dt)

    return {
        "document_id": document.id,
        "query": q,
        "filters": {
            "risk_level": risk_level,
            "category": category,
        },
        "page_matches": page_matches,
        "clause_matches": clause_matches,
        "party_matches": party_matches,
        "date_matches": date_matches,
        "total_matches": len(page_matches) + len(clause_matches) + len(party_matches) + len(date_matches),
    }
