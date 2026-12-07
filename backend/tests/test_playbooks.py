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


def test_compliance_playbooks_evaluation():
    r = client.post("/api/auth/register", json={
        "email": "playbook@example.com",
        "full_name": "Playbook Tester",
        "password": "PlaybookPassword1",
    })
    assert r.status_code == 201
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    # List playbooks
    r = client.get("/api/playbooks", headers=headers)
    assert r.status_code == 200
    pbs = r.json()["playbooks"]
    assert len(pbs) >= 3
    assert any(p["id"] == "saas-procurement" for p in pbs)

    # Load demo sample document
    r = client.post("/api/documents/demo", headers=headers)
    assert r.status_code == 200
    doc_id = r.json()["document"]["id"]

    # Evaluate demo document against SaaS Procurement playbook
    r = client.post("/api/playbooks/evaluate", headers=headers, json={
        "document_id": doc_id,
        "playbook_id": "saas-procurement",
    })
    assert r.status_code == 200
    ev = r.json()["evaluation"]
    assert ev["playbook_id"] == "saas-procurement"
    assert ev["summary"]["failed"] >= 3  # 3-month cap, 90-day notice, 18% hike, 100% damages
    assert 0 <= ev["compliance_score"] <= 100

    # Invalid playbook returns 400
    r = client.post("/api/playbooks/evaluate", headers=headers, json={
        "document_id": doc_id,
        "playbook_id": "nonexistent-playbook",
    })
    assert r.status_code == 400
