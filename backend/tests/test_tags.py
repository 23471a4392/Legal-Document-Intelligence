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


def test_document_tagging_lifecycle():
    r = client.post("/api/auth/register", json={
        "email": "tags@example.com",
        "full_name": "Tag Tester",
        "password": "TagPassword1",
    })
    assert r.status_code == 201
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    r = client.post("/api/documents/demo", headers=headers)
    assert r.status_code == 200
    doc_id = r.json()["document"]["id"]

    # Add tag
    r = client.post(f"/api/tags/document/{doc_id}", headers=headers, json={
        "tag_name": "Vendor Review",
        "color_hex": "#7D2935",
    })
    assert r.status_code == 201
    tag = r.json()["tag"]
    assert tag["tag_name"] == "vendor-review"
    tag_id = tag["id"]

    # Duplicate tag returns 409
    r = client.post(f"/api/tags/document/{doc_id}", headers=headers, json={
        "tag_name": "vendor-review",
    })
    assert r.status_code == 409

    # List user tags
    r = client.get("/api/tags", headers=headers)
    assert r.status_code == 200
    assert r.json()["tags"][0]["count"] == 1

    # Remove tag
    r = client.delete(f"/api/tags/document/{doc_id}/{tag_id}", headers=headers)
    assert r.status_code == 200
