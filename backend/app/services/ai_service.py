import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import settings
from app.core.security import decrypt_api_key
from app.db.models import User

logger = logging.getLogger("legallens.ai")


class AIConfigurationError(Exception):
    pass


class AIProviderError(Exception):
    pass


def resolve_ai_credentials(user: Optional[User]) -> Tuple[str, str, str]:
    """
    Resolve (provider, api_key, model_name) from user settings or environment fallback.
    Raises AIConfigurationError if no API key is available.
    """
    provider = (user.ai_provider if user and user.ai_provider else settings.AI_PROVIDER).lower().strip()
    user_key = decrypt_api_key(user.ai_api_key_encrypted) if user and user.ai_api_key_encrypted else ""

    if provider == "openai":
        api_key = user_key or settings.OPENAI_API_KEY
        model = settings.OPENAI_MODEL
        if not api_key:
            raise AIConfigurationError(
                "OpenAI API key is not configured. Add your key in Settings -> AI Provider or set OPENAI_API_KEY in .env."
            )
        return "openai", api_key, model

    # Default to Gemini
    api_key = user_key or settings.GEMINI_API_KEY
    model = settings.GEMINI_MODEL
    if not api_key:
        raise AIConfigurationError(
            "Gemini API key is not configured. Add your key in Settings -> AI Provider or set GEMINI_API_KEY in .env."
        )
    return "gemini", api_key, model


def _extract_json_from_text(raw: str) -> Dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise AIProviderError("AI provider returned malformed JSON output.")


async def _call_gemini(prompt: str, system_instruction: str, api_key: str, model: str) -> Dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.15,
            "responseMimeType": "application/json",
        },
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(url, json=payload)

    if resp.status_code != 200:
        detail = resp.text[:400]
        logger.error("Gemini API error (%s): %s", resp.status_code, detail)
        raise AIProviderError(f"Gemini API request failed ({resp.status_code}): {detail}")

    data = resp.json()
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as exc:
        raise AIProviderError(f"Unexpected Gemini response structure: {exc}")

    return _extract_json_from_text(text)


async def _call_openai(prompt: str, system_instruction: str, api_key: str, model: str) -> Dict[str, Any]:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": 0.15,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": prompt},
        ],
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(url, headers=headers, json=payload)

    if resp.status_code != 200:
        detail = resp.text[:400]
        logger.error("OpenAI API error (%s): %s", resp.status_code, detail)
        raise AIProviderError(f"OpenAI API request failed ({resp.status_code}): {detail}")

    data = resp.json()
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise AIProviderError(f"Unexpected OpenAI response structure: {exc}")

    return _extract_json_from_text(text)


async def _invoke_ai_json(
    prompt: str,
    system_instruction: str,
    provider: str,
    api_key: str,
    model: str,
) -> Dict[str, Any]:
    if provider == "openai":
        return await _call_openai(prompt, system_instruction, api_key, model)
    return await _call_gemini(prompt, system_instruction, api_key, model)


ANALYSIS_SYSTEM_PROMPT = """You are LegalLens, an expert legal document intelligence assistant.
Analyze ONLY the provided extracted document text. Never invent clauses, dates, parties, or page numbers that are not present in the document.
Remember: You provide AI-assisted document understanding, not certified legal advice.

Return a single valid JSON object with this exact schema:
{
  "executive_summary": "Clear 2-4 paragraph plain-English summary of the agreement, its purpose, and key takeaways.",
  "document_category": "e.g. NDA, Employment Agreement, SaaS Agreement, Lease Agreement, Service Agreement, MSA, Partnership Agreement, Other",
  "overall_risk_score": 0-100 integer (0=no risk, 100=extreme risk),
  "risk_level": "Critical" | "High" | "Medium" | "Low" | "Informational",
  "review_priority": "Immediate Legal Counsel" | "High Priority Review" | "Standard Review" | "Low Priority",
  "parties": [
    {"name": "Entity or person name", "role": "e.g. Disclosing Party / Client / Vendor", "page_number": 1}
  ],
  "dates_and_deadlines": [
    {"label": "Effective Date / Renewal Deadline / Notice Period", "value": "Exact date or timeframe", "page_number": 1}
  ],
  "clauses": [
    {
      "clause_title": "Descriptive title",
      "category": "One of: Important Clause, Risk Identification, Legal Obligation, Payment Terms, Termination, Confidentiality, Liability, Penalty, Dispute Resolution, Unusual Condition",
      "original_text": "Exact verbatim excerpt from the document",
      "page_number": 1,
      "explanation": "Clear explanation in simple English",
      "risk_level": "Critical" | "High" | "Medium" | "Low" | "Informational",
      "why_it_matters": "Practical impact on the signing party",
      "lawyer_questions": ["Specific question 1 to ask a qualified lawyer", "Specific question 2"]
    }
  ],
  "missing_clauses": [
    {
      "clause_name": "Name of standard protective clause missing from this document",
      "importance": "High" | "Medium" | "Low",
      "explanation": "Why its absence creates ambiguity or risk",
      "recommended_addition": "What to ask for"
    }
  ],
  "unusual_conditions": [
    {
      "title": "Unusual or one-sided condition",
      "original_text": "Verbatim excerpt",
      "page_number": 1,
      "risk_level": "Critical" | "High" | "Medium" | "Low",
      "explanation": "Why this deviates from market norms"
    }
  ],
  "recommendations": [
    "Actionable negotiation or review recommendation 1",
    "Actionable recommendation 2"
  ]
}

Ensure you thoroughly cover:
1. Document summarization
2. Important clause extraction
3. Risk identification
4. Legal obligation detection
5. Payment terms analysis
6. Termination clause analysis
7. Confidentiality clause analysis
8. Liability clause analysis
9. Penalty clause identification
10. Missing clause detection
11. Unusual conditions identification
12. Contract date and deadline extraction
13. Parties and organization identification
14. Dispute resolution clause analysis
"""


async def analyze_document_content(
    full_text: str,
    filename: str,
    provider: str,
    api_key: str,
    model: str,
) -> Dict[str, Any]:
    truncated_text = full_text[:95000]
    prompt = f"""Analyze the following legal document named "{filename}".
Each page is marked with `--- PAGE N ---`. Cite accurate page numbers for every finding.

DOCUMENT TEXT:
{truncated_text}
"""
    result = await _invoke_ai_json(prompt, ANALYSIS_SYSTEM_PROMPT, provider, api_key, model)

    # Compute risk distribution from extracted clauses
    dist = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0, "Informational": 0}
    for clause in result.get("clauses", []):
        lvl = clause.get("risk_level", "Informational")
        if lvl in dist:
            dist[lvl] += 1
        else:
            dist["Informational"] += 1
    result["risk_distribution"] = dist
    return result


CHAT_SYSTEM_PROMPT = """You are LegalLens Document Assistant. Answer the user's question strictly using the provided document text.
Cite exact page numbers in `page_references` (integers) and mention them in your answer.
If the document does not address the question, explicitly state that the document does not contain that information.
Never provide certified legal advice.

Return a valid JSON object:
{
  "answer": "Clear, structured answer referencing actual clauses and page numbers.",
  "page_references": [1, 2],
  "follow_up_questions": ["Relevant follow-up 1", "Relevant follow-up 2", "Relevant follow-up 3"]
}
"""


async def chat_with_document_content(
    full_text: str,
    filename: str,
    history: List[Dict[str, str]],
    question: str,
    provider: str,
    api_key: str,
    model: str,
) -> Dict[str, Any]:
    truncated_text = full_text[:85000]
    history_str = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in history[-8:]
    )
    prompt = f"""DOCUMENT NAME: {filename}

DOCUMENT TEXT:
{truncated_text}

CONVERSATION HISTORY:
{history_str or "None"}

USER QUESTION:
{question}
"""
    return await _invoke_ai_json(prompt, CHAT_SYSTEM_PROMPT, provider, api_key, model)


COMPARE_SYSTEM_PROMPT = """You are LegalLens Contract Comparison Engine.
Compare Document A and Document B objectively based ONLY on their extracted texts.

Return a valid JSON object:
{
  "summary": "High-level executive comparison of the two agreements.",
  "safer_for_signer": "Document A" | "Document B" | "Balanced / Depends on Role",
  "dimensions": [
    {
      "dimension": "Clause Differences",
      "doc_a_summary": "...",
      "doc_b_summary": "...",
      "key_difference": "...",
      "risk_impact": "Critical" | "High" | "Medium" | "Low" | "Informational"
    },
    {"dimension": "Payment Conditions", "doc_a_summary": "...", "doc_b_summary": "...", "key_difference": "...", "risk_impact": "..."},
    {"dimension": "Contract Duration & Renewal", "doc_a_summary": "...", "doc_b_summary": "...", "key_difference": "...", "risk_impact": "..."},
    {"dimension": "Termination Conditions", "doc_a_summary": "...", "doc_b_summary": "...", "key_difference": "...", "risk_impact": "..."},
    {"dimension": "Liability & Indemnification", "doc_a_summary": "...", "doc_b_summary": "...", "key_difference": "...", "risk_impact": "..."},
    {"dimension": "Confidentiality", "doc_a_summary": "...", "doc_b_summary": "...", "key_difference": "...", "risk_impact": "..."},
    {"dimension": "Penalty Conditions", "doc_a_summary": "...", "doc_b_summary": "...", "key_difference": "...", "risk_impact": "..."},
    {"dimension": "Missing Clauses", "doc_a_summary": "...", "doc_b_summary": "...", "key_difference": "...", "risk_impact": "..."}
  ]
}
"""


async def compare_two_documents(
    doc_a_name: str,
    doc_a_text: str,
    doc_b_name: str,
    doc_b_text: str,
    provider: str,
    api_key: str,
    model: str,
) -> Dict[str, Any]:
    prompt = f"""Compare these two legal documents across all 8 required dimensions:

=== DOCUMENT A ({doc_a_name}) ===
{doc_a_text[:45000]}

=== DOCUMENT B ({doc_b_name}) ===
{doc_b_text[:45000]}
"""
    return await _invoke_ai_json(prompt, COMPARE_SYSTEM_PROMPT, provider, api_key, model)
