import io
import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

# Use an isolated temporary SQLite database for tests
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""

from app.main import app  # noqa: E402
from app.db.database import init_db  # noqa: E402

init_db()
client = TestClient(app)


def _make_sample_pdf(text: str = "This Master Services Agreement is entered into on Jan 1, 2026.") -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.showPage()
    c.save()
    return buf.getvalue()


def test_full_legallens_backend_workflow():
    # 1. Health check
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    # 2. Register user
    email = "counsel@example.com"
    password = "SecurePassword1"
    r = client.post("/api/auth/register", json={
        "email": email,
        "full_name": "Elena Vance",
        "password": password,
    })
    assert r.status_code == 201
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Login & Me
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["user"]["email"] == email

    # 4. Upload invalid files (empty & non-PDF & corrupted)
    r = client.post("/api/documents/upload", headers=headers, files={"files": ("empty.pdf", b"", "application/pdf")})
    assert r.status_code == 400

    r = client.post("/api/documents/upload", headers=headers, files={"files": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400

    r = client.post("/api/documents/upload", headers=headers, files={"files": ("bad.pdf", b"%PDF-1.4 corrupted", "application/pdf")})
    assert r.status_code == 400

    # 5. Upload valid PDF
    pdf_bytes = _make_sample_pdf("Vendor liability is capped at $10,000. Payment due in 30 days.")
    r = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"files": ("Service_Agreement.pdf", pdf_bytes, "application/pdf")},
    )
    assert r.status_code == 200
    uploaded = r.json()["uploaded"]
    assert len(uploaded) == 1
    doc_id = uploaded[0]["id"]
    assert uploaded[0]["page_count"] == 1

    # 6. Private file streaming works with auth and fails without auth
    r = client.get(f"/api/documents/{doc_id}/file")
    assert r.status_code == 401
    r = client.get(f"/api/documents/{doc_id}/file", headers=headers)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"

    # 7. Real AI analysis without API key must return AI_KEY_REQUIRED (never silent mock!)
    r = client.post(f"/api/analysis/{doc_id}", headers=headers)
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "AI_KEY_REQUIRED"

    # 8. Chat without API key must also return AI_KEY_REQUIRED
    r = client.post(f"/api/chat/{doc_id}", headers=headers, json={"question": "What is this about?"})
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "AI_KEY_REQUIRED"

    # 9. Load explicitly labeled Demo Mode sample
    r = client.post("/api/documents/demo", headers=headers)
    assert r.status_code == 200
    demo_doc = r.json()["document"]
    assert demo_doc["is_demo"] is True
    demo_id = demo_doc["id"]

    # 10. Dashboard stats reflect real DB rows (2 uploaded, 1 analyzed)
    r = client.get("/api/dashboard/stats", headers=headers)
    assert r.status_code == 200
    stats = r.json()
    assert stats["total_documents_uploaded"] == 2
    assert stats["total_documents_analyzed"] == 1
    assert stats["high_risk_documents"] == 1

    # 11. PDF & CSV report downloads for analyzed demo doc
    r = client.get(f"/api/reports/{demo_id}/pdf", headers=headers)
    assert r.status_code == 200
    assert r.content.startswith(b"%PDF")

    r = client.get(f"/api/reports/{demo_id}/csv", headers=headers)
    assert r.status_code == 200
    assert b"Clause Title" in r.content

    # 12. Search & Filter
    r = client.get("/api/documents?search=Service_Agreement", headers=headers)
    assert r.status_code == 200
    assert len(r.json()["documents"]) == 1

    # 13. Delete uploaded document
    r = client.delete(f"/api/documents/{doc_id}", headers=headers)
    assert r.status_code == 200
    r = client.get(f"/api/documents/{doc_id}", headers=headers)
    assert r.status_code == 404

    # 14. Compare validation (cannot compare same document with itself)
    r = client.post("/api/compare", headers=headers, json={"doc_a_id": demo_id, "doc_b_id": demo_id})
    assert r.status_code == 400

    # 15. Settings update & privacy info
    r = client.put("/api/settings", headers=headers, json={
        "theme_preference": "light",
        "ai_provider": "openai",
        "retention_days": 30,
    })
    assert r.status_code == 200
    s = r.json()["settings"]
    assert s["theme_preference"] == "light"
    assert s["ai_provider"] == "openai"
    assert s["retention_days"] == 30
    assert "legal_disclaimer" in s["privacy_info"]

    # 16. Forgot & Reset Password flow
    r = client.post("/api/auth/forgot-password", json={"email": email})
    assert r.status_code == 200
    reset_token = r.json()["local_dev_reset_token"]
    assert reset_token

    new_pw = "UpdatedPassword2"
    r = client.post("/api/auth/reset-password", json={
        "email": email,
        "reset_token": reset_token,
        "new_password": new_pw,
    })
    assert r.status_code == 200

    r = client.post("/api/auth/login", json={"email": email, "password": new_pw})
    assert r.status_code == 200
