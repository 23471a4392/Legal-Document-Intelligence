import os
import tempfile
from fastapi.testclient import TestClient

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_tmp_db.name}")

from app.main import app  # noqa: E402
from app.db.database import init_db  # noqa: E402

init_db()
client = TestClient(app)


def test_document_clause_and_entity_search_endpoint():
    reg = client.post("/api/auth/register", json={
        "email": "searcher@example.com",
        "full_name": "Search Counsel",
        "password": "SearchPassword1",
    })
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    demo_res = client.post("/api/documents/demo", headers=headers)
    assert demo_res.status_code == 200
    doc_id = demo_res.json()["document"]["id"]

    # Search for party & clause text
    s_res = client.get(f"/api/documents/{doc_id}/search?q=Aurelia", headers=headers)
    assert s_res.status_code == 200
    body = s_res.json()
    assert len(body["page_matches"]) >= 1
    assert len(body["party_matches"]) >= 1

    # Filter clauses by risk_level=Critical or High
    f_res = client.get(f"/api/documents/{doc_id}/search?risk_level=Critical", headers=headers)
    assert f_res.status_code == 200
    for clause in f_res.json()["clause_matches"]:
        assert clause["risk_level"].lower() == "critical"
