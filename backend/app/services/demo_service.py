import io
import json
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def build_demo_contract_pdf_bytes() -> bytes:
    """Generate a realistic 3-page sample Master Services & NDA Agreement PDF for Demo Mode."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title="Demo Master Services Agreement")
    styles = getSampleStyleSheet()
    story = []

    sections = [
        ("MASTER SERVICES & CONFIDENTIALITY AGREEMENT (DEMO SAMPLE)", [
            "This Master Services & Confidentiality Agreement ('Agreement') is entered into as of January 15, 2026 ('Effective Date'), by and between Aurelia Cloud Systems Inc., a Delaware corporation ('Provider'), and Meridian Legal Partners LLP ('Client').",
            "1. SCOPE OF SERVICES. Provider shall deliver cloud document indexing and analytics software services as set forth in applicable Statements of Work. Initial term is twenty-four (24) months from the Effective Date, automatically renewing for successive twelve (12) month periods unless either party provides written notice at least ninety (90) days prior to expiration.",
            "2. FEES AND PAYMENT TERMS. Client shall pay an annual platform fee of $48,000 USD, invoiced annually in advance and due within fifteen (15) days of invoice date. Late payments shall accrue interest at 2.0% per month or the maximum rate permitted by law, plus a $1,500 administrative reinstatement fee if suspended.",
        ]),
        ("3. CONFIDENTIALITY & DATA HANDLING", [
            "Each party ('Receiving Party') agrees to maintain in strict confidence all non-public business, technical, and client data ('Confidential Information') disclosed by the other party ('Disclosing Party') for a period of five (5) years following termination.",
            "4. LIMITATION OF LIABILITY & INDEMNIFICATION. EXCEPT FOR BREACHES OF CONFIDENTIALITY, IN NO EVENT SHALL PROVIDER'S AGGREGATE LIABILITY EXCEED THE FEES PAID BY CLIENT IN THE THREE (3) MONTHS PRECEDING THE CLAIM. Client agrees to indemnify, defend, and hold harmless Provider from any third-party claims arising out of Client's uploaded content, including regulatory fines, without any corresponding cap on Client's indemnification obligations.",
            "5. TERMINATION & EARLY EXIT PENALTY. Provider may terminate this Agreement for convenience upon thirty (30) days' written notice. Client may only terminate for uncured material breach after sixty (60) days' written notice. If Client terminates early for any other reason, Client shall immediately pay 100% of all remaining fees for the then-current term as liquidated damages.",
        ]),
        ("6. GOVERNING LAW & DISPUTE RESOLUTION", [
            "This Agreement shall be governed by the laws of the State of Delaware, without regard to conflict-of-law principles. Any dispute arising out of or relating to this Agreement shall be resolved exclusively by binding arbitration administered by AAA in Wilmington, Delaware. Each party waives any right to a jury trial or class action.",
            "7. UNUSUAL CONDITIONS & AUDIT RIGHTS. Provider reserves the right to modify pricing by up to 18% upon each automatic renewal without prior consent and may audit Client's usage records remotely at any time.",
            "IN WITNESS WHEREOF, the parties have executed this Agreement as of the Effective Date.",
        ]),
    ]

    for idx, (heading, paragraphs) in enumerate(sections):
        story.append(Paragraph(f"<b>{heading}</b>", styles["Heading2"]))
        story.append(Spacer(1, 10))
        for p in paragraphs:
            story.append(Paragraph(p, styles["BodyText"]))
            story.append(Spacer(1, 10))
        if idx < len(sections) - 1:
            from reportlab.platypus import PageBreak
            story.append(PageBreak())

    doc.build(story)
    return buffer.getvalue()


def get_demo_analysis_payload() -> dict:
    clauses = [
        {
            "clause_title": "Asymmetric Liability Cap & Uncapped Client Indemnity",
            "category": "Liability",
            "original_text": "IN NO EVENT SHALL PROVIDER'S AGGREGATE LIABILITY EXCEED THE FEES PAID BY CLIENT IN THE THREE (3) MONTHS PRECEDING THE CLAIM. Client agrees to indemnify, defend, and hold harmless Provider from any third-party claims... without any corresponding cap on Client's indemnification obligations.",
            "page_number": 2,
            "explanation": "The vendor's maximum financial responsibility is capped at just 3 months of fees ($12,000), while the client has unlimited financial liability to defend and pay for third-party claims.",
            "risk_level": "Critical",
            "why_it_matters": "If a major data breach or service failure occurs, your recovery is severely restricted while your exposure remains unlimited.",
            "lawyer_questions": [
                "Can we negotiate a mutual liability cap equal to 12 months of fees?",
                "Should IP infringement and gross negligence be carved out of the Provider's liability cap?",
            ],
        },
        {
            "clause_title": "100% Early Termination Liquidated Damages Penalty",
            "category": "Penalty",
            "original_text": "If Client terminates early for any other reason, Client shall immediately pay 100% of all remaining fees for the then-current term as liquidated damages.",
            "page_number": 2,
            "explanation": "If you cancel the contract early for convenience, you must pay the entire remaining balance of the 24-month or 12-month renewal term immediately.",
            "risk_level": "High",
            "why_it_matters": "Locks your organization into the full financial commitment even if the software no longer meets business needs.",
            "lawyer_questions": [
                "Can we replace the 100% acceleration penalty with a 60-day termination for convenience option?",
            ],
        },
        {
            "clause_title": "Auto-Renewal with 90-Day Notice & Unilateral 18% Price Hike",
            "category": "Unusual Condition",
            "original_text": "automatically renewing for successive twelve (12) month periods unless either party provides written notice at least ninety (90) days prior to expiration... Provider reserves the right to modify pricing by up to 18% upon each automatic renewal without prior consent.",
            "page_number": 1,
            "explanation": "The contract renews automatically for a year unless you cancel 90 days in advance, and the vendor can raise prices by up to 18% at renewal.",
            "risk_level": "High",
            "why_it_matters": "Missing the 90-day window locks you in for another year at a substantially higher rate.",
            "lawyer_questions": [
                "Can we reduce the renewal notice window to 30 days and cap annual price increases at CPI or 5%?",
            ],
        },
        {
            "clause_title": "Annual Upfront Payment & 2% Monthly Late Interest",
            "category": "Payment Terms",
            "original_text": "Client shall pay an annual platform fee of $48,000 USD, invoiced annually in advance and due within fifteen (15) days of invoice date. Late payments shall accrue interest at 2.0% per month... plus a $1,500 administrative reinstatement fee.",
            "page_number": 1,
            "explanation": "Full $48,000 annual fee is due within 15 days. Late payments incur 24% annualized interest plus a $1,500 reinstatement fee.",
            "risk_level": "Medium",
            "why_it_matters": "Net-15 payment terms are tight for enterprise accounts payable cycles and carry steep late penalties.",
            "lawyer_questions": [
                "Can we change payment terms from Net 15 to Net 30 or Net 45?",
            ],
        },
        {
            "clause_title": "Five-Year Mutual Confidentiality Obligation",
            "category": "Confidentiality",
            "original_text": "Each party ('Receiving Party') agrees to maintain in strict confidence all non-public business, technical, and client data ('Confidential Information')... for a period of five (5) years following termination.",
            "page_number": 2,
            "explanation": "Both parties must protect each other's confidential information for 5 years after the contract ends.",
            "risk_level": "Low",
            "why_it_matters": "Standard protection, though trade secrets typically warrant protection for as long as they remain trade secrets.",
            "lawyer_questions": [
                "Should trade secrets be protected indefinitely rather than expiring after 5 years?",
            ],
        },
        {
            "clause_title": "Mandatory Binding AAA Arbitration & Jury Waiver",
            "category": "Dispute Resolution",
            "original_text": "Any dispute arising out of or relating to this Agreement shall be resolved exclusively by binding arbitration administered by AAA in Wilmington, Delaware. Each party waives any right to a jury trial or class action.",
            "page_number": 3,
            "explanation": "Disputes cannot go to court or a jury; they must be resolved through private AAA arbitration in Delaware.",
            "risk_level": "Informational",
            "why_it_matters": "Arbitration can be faster but limits appeal rights and requires travel/counsel in Delaware.",
            "lawyer_questions": [
                "Is Wilmington, Delaware an acceptable venue for our organization?",
            ],
        },
    ]

    return {
        "executive_summary": (
            "[DEMO MODE SAMPLE] This Master Services & Confidentiality Agreement between Aurelia Cloud Systems Inc. "
            "and Meridian Legal Partners LLP establishes a 24-month cloud software subscription at $48,000/year. "
            "While confidentiality and dispute resolution terms are relatively standard, the agreement is heavily "
            "weighted in favor of the Provider—featuring a 3-month liability cap paired with uncapped Client indemnification, "
            "a 100% early termination penalty, and unilateral renewal price increases of up to 18%."
        ),
        "document_category": "Master Services Agreement",
        "overall_risk_score": 76,
        "risk_level": "High",
        "review_priority": "High Priority Review",
        "parties": [
            {"name": "Aurelia Cloud Systems Inc.", "role": "Provider (Delaware Corp.)", "page_number": 1},
            {"name": "Meridian Legal Partners LLP", "role": "Client", "page_number": 1},
        ],
        "dates_and_deadlines": [
            {"label": "Effective Date", "value": "January 15, 2026", "page_number": 1},
            {"label": "Initial Term", "value": "24 Months", "page_number": 1},
            {"label": "Non-Renewal Notice Deadline", "value": "90 days prior to expiration", "page_number": 1},
            {"label": "Invoice Payment Due", "value": "15 days from invoice date", "page_number": 1},
        ],
        "clauses": clauses,
        "missing_clauses": [
            {
                "clause_name": "Service Level Agreement (SLA) & Uptime Remedies",
                "importance": "High",
                "explanation": "No uptime guarantee, response time commitment, or service credit mechanism is included.",
                "recommended_addition": "Add a 99.9% uptime SLA with pro-rata service credits and termination right for chronic downtime.",
            },
            {
                "clause_name": "Data Processing Addendum (DPA) & Breach Notification",
                "importance": "High",
                "explanation": "No timeline is specified for notifying Client in the event of a security breach.",
                "recommended_addition": "Require breach notification within 48 hours and compliance with applicable privacy laws.",
            },
        ],
        "unusual_conditions": [
            {
                "title": "Unilateral 18% Renewal Price Increase",
                "original_text": "Provider reserves the right to modify pricing by up to 18% upon each automatic renewal without prior consent.",
                "page_number": 2,
                "risk_level": "High",
                "explanation": "Most enterprise SaaS agreements cap annual increases at 3%–5% or CPI.",
            }
        ],
        "risk_distribution": {"Critical": 1, "High": 2, "Medium": 1, "Low": 1, "Informational": 1},
        "recommendations": [
            "Negotiate a mutual liability cap of 12 months' fees and cap Client indemnification obligations.",
            "Reduce non-renewal notice from 90 days to 30 days and cap renewal price increases at 5%.",
            "Request Net 30 payment terms and remove the $1,500 administrative reinstatement fee.",
            "Attach a formal Data Processing Addendum (DPA) and Service Level Agreement (SLA).",
        ],
    }
