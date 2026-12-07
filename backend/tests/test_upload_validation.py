import io
import os
import tempfile
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_tmp_db.name}")

from app.main import app  # noqa: E402
from app.db.database import init_db  # noqa: E402

init_db()
client = TestClient(app)


def _valid_pdf_bytes() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, "Non-Disclosure Agreement between Alpha Corp and Beta LLC.")
    c.showPage()
    c.save()
    return buf.getvalue()


def test_upload_validation_and_batch_counts():
    reg = client.post("/api/auth/register", json={
        "email": "uploader@example.com",
        "full_name": "Upload Validator",
        "password": "UploadPassword1",
    })
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Non-PDF rejected
    res_txt = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"files": ("notes.txt", b"hello world", "text/plain")},
    )
    assert res_txt.status_code == 400

    # Empty PDF rejected
    res_empty = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"files": ("empty.pdf", b"", "application/pdf")},
    )
    assert res_empty.status_code == 400

    # Valid PDF + invalid file in same batch returns partial success counts
    res_mixed = client.post(
        "/api/documents/upload",
        headers=headers,
        files=[
            ("files", ("valid_nda.pdf", _valid_pdf_bytes(), "application/pdf")),
            ("files", ("corrupt.pdf", b"%PDF-1.4\nbad", "application/pdf")),
        ],
    )
    assert res_mixed.status_code == 200
    payload = res_mixed.json()
    assert payload["uploaded_count"] == 1
    assert payload["failed_count"] == 1
