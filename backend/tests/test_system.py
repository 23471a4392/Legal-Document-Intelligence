import os
import tempfile
from fastapi.testclient import TestClient

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"

from app.main import app  # noqa: E402
from app.db.database import init_db  # noqa: E402

init_db()
client = TestClient(app)


def test_system_diagnostics_endpoint():
    # Requires auth
    r = client.get("/api/system/diagnostics")
    assert r.status_code == 401

    r = client.post("/api/auth/register", json={
        "email": "sys@example.com",
        "full_name": "Sys Admin",
        "password": "SysPassword1",
    })
    assert r.status_code == 201
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    r = client.get("/api/system/diagnostics", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["database_connected"] is True
    assert data["database_dialect"] == "sqlite"
    assert "ocr_tesseract_available" in data
    assert "ai_providers" in data
