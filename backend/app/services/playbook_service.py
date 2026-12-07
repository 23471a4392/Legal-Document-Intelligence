import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List

from app.db.models import Analysis, Document


@dataclass(frozen=True)
class PlaybookRule:
    rule_id: str
    title: str
    severity: str  # Critical | High | Medium | Low
    description: str
    required_keywords: List[str]
    forbidden_patterns: List[str]
    remediation: str


@dataclass(frozen=True)
class PlaybookDefinition:
    id: str
    name: str
    category: str
    description: str
    rules: List[PlaybookRule]


PLAYBOOKS: Dict[str, PlaybookDefinition] = {
    "saas-procurement": PlaybookDefinition(
        id="saas-procurement",
        name="Enterprise SaaS Procurement Standard",
        category="Master Services Agreement",
        description="Evaluates vendor SaaS agreements for liability caps, auto-renewal windows, SLA remedies, and breach notice.",
        rules=[
            PlaybookRule(
                rule_id="SAAS-01",
                title="Balanced Liability Cap (12-Month Minimum)",
                severity="Critical",
                description="Vendor liability cap should be at least 12 months of fees and not capped at 3 months or less.",
                required_keywords=["liability", "cap", "exceed"],
                forbidden_patterns=[r"three\s*\(\s*3\s*\)\s*months", r"3\s*months\s*preceding"],
                remediation="Negotiate a mutual liability cap equal to at least 12 months of fees paid.",
            ),
            PlaybookRule(
                rule_id="SAAS-02",
                title="Reasonable Non-Renewal Notice (<= 30 Days)",
                severity="High",
                description="Auto-renewal notice periods should not exceed 30-45 days.",
                required_keywords=["renewal", "notice"],
                forbidden_patterns=[r"ninety\s*\(\s*90\s*\)\s*days", r"90\s*days\s*prior"],
                remediation="Reduce the non-renewal notice window from 90 days to 30 days.",
            ),
            PlaybookRule(
                rule_id="SAAS-03",
                title="Price Increase Cap at Renewal",
                severity="High",
                description="Unilateral renewal price increases above 5% expose budget predictability.",
                required_keywords=["pricing", "fee"],
                forbidden_patterns=[r"18%", r"15%", r"20%", r"without\s+prior\s+consent"],
                remediation="Cap annual renewal price increases at CPI or 5% maximum.",
            ),
            PlaybookRule(
                rule_id="SAAS-04",
                title="Early Termination Acceleration Penalty",
                severity="High",
                description="Avoid 100% remaining-term liquidated damages for early termination.",
                required_keywords=["termination"],
                forbidden_patterns=[r"100%\s+of\s+all\s+remaining\s+fees", r"liquidated\s+damages"],
                remediation="Replace 100% fee acceleration with a 60-day convenience termination or pro-rata refund.",
            ),
            PlaybookRule(
                rule_id="SAAS-05",
                title="Governing Law & Dispute Resolution",
                severity="Medium",
                description="Agreement should clearly specify governing law and dispute forum.",
                required_keywords=["governing law", "arbitration", "jurisdiction"],
                forbidden_patterns=[],
                remediation="Ensure governing law and venue are acceptable to corporate counsel.",
            ),
        ],
    ),
    "mutual-nda": PlaybookDefinition(
        id="mutual-nda",
        name="Mutual Non-Disclosure Agreement (NDA)",
        category="NDA",
        description="Checks confidentiality duration, exclusions, return/destruction of data, and injunctive relief.",
        rules=[
            PlaybookRule(
                rule_id="NDA-01",
                title="Confidentiality Survival Period",
                severity="Medium",
                description="Confidentiality obligations should explicitly state a survival term (e.g., 3-5 years).",
                required_keywords=["confidential", "years"],
                forbidden_patterns=[],
                remediation="Specify a 3-to-5-year survival period and perpetual protection for trade secrets.",
            ),
            PlaybookRule(
                rule_id="NDA-02",
                title="Standard Public Domain Exclusions",
                severity="High",
                description="NDA must exclude information that becomes publicly available without breach.",
                required_keywords=["public", "confidential"],
                forbidden_patterns=[],
                remediation="Add standard exclusions for public domain, prior knowledge, and independent development.",
            ),
            PlaybookRule(
                rule_id="NDA-03",
                title="No Uncapped Indemnification in NDA",
                severity="Critical",
                description="NDAs should not smuggle in uncapped third-party indemnification obligations.",
                required_keywords=["confidential"],
                forbidden_patterns=[r"without\s+any\s+corresponding\s+cap", r"unlimited\s+indemn"],
                remediation="Remove uncapped indemnification language from standard NDA terms.",
            ),
        ],
    ),
    "dpa-privacy": PlaybookDefinition(
        id="dpa-privacy",
        name="Data Processing & Privacy Compliance",
        category="DPA",
        description="Evaluates data handling, breach notification timelines, sub-processors, and deletion obligations.",
        rules=[
            PlaybookRule(
                rule_id="DPA-01",
                title="Security Breach Notification Window",
                severity="Critical",
                description="Processor must commit to timely breach notification (e.g., 48-72 hours).",
                required_keywords=["breach", "notify", "notification"],
                forbidden_patterns=[],
                remediation="Add an explicit 48-hour or 72-hour security incident notification requirement.",
            ),
            PlaybookRule(
                rule_id="DPA-02",
                title="Data Return or Deletion on Termination",
                severity="High",
                description="Requires return or certified deletion of personal data upon contract end.",
                required_keywords=["delete", "return", "data"],
                forbidden_patterns=[],
                remediation="Include a 30-day post-termination data deletion and certification clause.",
            ),
        ],
    ),
}


def list_playbooks() -> List[Dict[str, Any]]:
    return [
        {
            "id": pb.id,
            "name": pb.name,
            "category": pb.category,
            "description": pb.description,
            "rule_count": len(pb.rules),
            "rules": [
                {
                    "rule_id": r.rule_id,
                    "title": r.title,
                    "severity": r.severity,
                    "description": r.description,
                    "remediation": r.remediation,
                }
                for r in pb.rules
            ],
        }
        for pb in PLAYBOOKS.values()
    ]


def evaluate_document_against_playbook(doc: Document, playbook_id: str) -> Dict[str, Any]:
    pb = PLAYBOOKS.get(playbook_id)
    if not pb:
        raise ValueError(f"Unknown playbook '{playbook_id}'.")

    text_lower = (doc.extracted_text or "").lower()
    analysis: Analysis | None = doc.analysis
    missing_clauses = json.loads(analysis.missing_clauses_json or "[]") if analysis else []

    rule_results = []
    passed = 0
    warned = 0
    failed = 0

    for rule in pb.rules:
        forbidden_hits = [
            pat for pat in rule.forbidden_patterns if re.search(pat, text_lower, re.IGNORECASE)
        ]
        keyword_hits = [kw for kw in rule.required_keywords if kw.lower() in text_lower]

        if forbidden_hits:
            status = "FAIL"
            failed += 1
            finding = f"Detected prohibited/high-risk pattern(s) matching policy rule {rule.rule_id}."
        elif len(keyword_hits) == 0 and rule.required_keywords:
            status = "WARN"
            warned += 1
            finding = f"Expected protective terms ({', '.join(rule.required_keywords)}) were not found in extracted text."
        else:
            status = "PASS"
            passed += 1
            finding = f"Policy check satisfied ({len(keyword_hits)}/{len(rule.required_keywords)} key terms verified)."

        rule_results.append({
            "rule_id": rule.rule_id,
            "title": rule.title,
            "severity": rule.severity,
            "status": status,
            "finding": finding,
            "remediation": rule.remediation if status != "PASS" else "No remediation required.",
        })

    total_rules = len(pb.rules)
    compliance_score = round((passed * 100 + warned * 50) / max(1, total_rules))

    return {
        "document_id": doc.id,
        "document_name": doc.original_filename,
        "playbook_id": pb.id,
        "playbook_name": pb.name,
        "compliance_score": compliance_score,
        "summary": {
            "total_rules": total_rules,
            "passed": passed,
            "warned": warned,
            "failed": failed,
            "missing_clauses_from_ai": len(missing_clauses),
        },
        "results": rule_results,
    }
