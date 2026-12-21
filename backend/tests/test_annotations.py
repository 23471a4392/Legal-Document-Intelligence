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


def test_clause_annotations_workflow():
    r = client.post("/api/auth/register", json={
        "email": "reviewer@example.com",
        "full_name": "Legal Reviewer",
        "password": "ReviewPassword1",
    })
    assert r.status_code == 201
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    r = client.post("/api/documents/demo", headers=headers)
    assert r.status_code == 200
    doc_id = r.json()["document"]["id"]

    # Create annotation
    r = client.post(f"/api/annotations/{doc_id}", headers=headers, json={
        "clause_index": 0,
        "clause_title": "Asymmetric Liability Cap",
        "status": "escalated",
        "note": "Escalate to General Counsel for 12-month cap counterproposal.",
    })
    assert r.status_code == 200
    ann_id = r.json()["annotation"]["id"]
    assert r.json()["annotation"]["status"] == "escalated"

    # Update same clause index
    r = client.post(f"/api/annotations/{doc_id}", headers=headers, json={
        "clause_index": 0,
        "clause_title": "Asymmetric Liability Cap",
        "status": "approved",
        "note": "Counterparty accepted 12-month mutual cap.",
    })
    assert r.status_code == 200
    assert r.json()["annotation"]["status"] == "approved"

    # List & summary
    r = client.get(f"/api/annotations/{doc_id}", headers=headers)
    assert r.status_code == 200
    assert r.json()["summary"]["total"] == 1
    assert r.json()["summary"]["approved"] == 1

    # Delete annotation
    r = client.delete(f"/api/annotations/{doc_id}/{ann_id}", headers=headers)
    assert r.status_code == 200
