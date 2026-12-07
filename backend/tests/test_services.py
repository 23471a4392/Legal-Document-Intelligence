import json
from datetime import datetime, timezone
from types import SimpleNamespace
import pytest

from app.services.demo_service import build_demo_contract_pdf_bytes, get_demo_analysis_payload
from app.services.pdf_service import PDFProcessingError, validate_and_extract_pdf
from app.services.report_service import generate_csv_report, generate_pdf_report


def test_pdf_validation_rejects_empty_and_non_pdf_bytes():
    with pytest.raises(PDFProcessingError) as empty_exc:
        validate_and_extract_pdf(b"", "empty.pdf")
    assert empty_exc.value.code == "EMPTY_FILE"

    with pytest.raises(PDFProcessingError) as non_pdf_exc:
        validate_and_extract_pdf(b"not a pdf document", "notes.txt")
    assert non_pdf_exc.value.code == "UNSUPPORTED_FILE"


def test_pdf_validation_rejects_corrupted_pdf_bytes():
    with pytest.raises(PDFProcessingError) as corrupt_exc:
        validate_and_extract_pdf(b"%PDF-1.4\ncorrupted-body-content", "broken.pdf")
    assert corrupt_exc.value.code == "CORRUPTED_PDF"


def test_demo_pdf_generation_and_page_extraction():
    pdf_bytes = build_demo_contract_pdf_bytes()
    assert pdf_bytes.startswith(b"%PDF-")

    extracted = validate_and_extract_pdf(pdf_bytes, "demo_msa.pdf")
    assert extracted.page_count == 3
    assert extracted.is_ocr is False
    assert "Aurelia Cloud Systems" in extracted.full_text
    assert len(extracted.pages) == 3


def test_report_generation_pdf_and_csv():
    demo_payload = get_demo_analysis_payload()
    doc = SimpleNamespace(
        original_filename="Demo_MSA.pdf",
        page_count=3,
        file_size=4096,
    )
    analysis = SimpleNamespace(
        created_at=datetime.now(timezone.utc),
        provider_used="demo",
        model_used="demo-engine",
        overall_risk_score=demo_payload["overall_risk_score"],
        risk_level=demo_payload["risk_level"],
        review_priority=demo_payload["review_priority"],
        document_category=demo_payload["document_category"],
        executive_summary=demo_payload["executive_summary"],
        clauses_json=json.dumps(demo_payload["clauses"]),
        missing_clauses_json=json.dumps(demo_payload["missing_clauses"]),
        unusual_conditions_json=json.dumps(demo_payload["unusual_conditions"]),
        dates_and_deadlines_json=json.dumps(demo_payload["dates_and_deadlines"]),
        parties_json=json.dumps(demo_payload["parties"]),
        recommendations_json=json.dumps(demo_payload["recommendations"]),
    )

    pdf_out = generate_pdf_report(doc, analysis)
    assert pdf_out.startswith(b"%PDF-")
    assert len(pdf_out) > 1000

    csv_out = generate_csv_report(doc, analysis)
    csv_text = csv_out.decode("utf-8-sig")
    assert "Demo_MSA.pdf" in csv_text
    assert "Clause Title" in csv_text
