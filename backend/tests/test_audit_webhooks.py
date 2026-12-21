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


def test_audit_logs_and_webhooks_crud():
    r = client.post("/api/auth/register", json={
        "email": "audit@example.com",
        "full_name": "Audit Tester",
        "password": "AuditPassword1",
    })
    assert r.status_code == 201
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    # Create webhook
    r = client.post("/api/webhooks", headers=headers, json={
        "name": "Compliance Slack Hook",
        "target_url": "https://hooks.example.com/legallens",
        "event_types": ["analysis.completed", "high_risk.detected"],
    })
    assert r.status_code == 201
    hook = r.json()["webhook"]
    assert hook["secret_preview"].startswith("llwh_")
    hook_id = hook["id"]

    # List webhooks masks secret
    r = client.get("/api/webhooks", headers=headers)
    assert r.status_code == 200
    listed = r.json()["webhooks"]
    assert len(listed) == 1
    assert "..." in listed[0]["secret_preview"]

    # Toggle webhook
    r = client.patch(f"/api/webhooks/{hook_id}", headers=headers, json={"is_active": False})
    assert r.status_code == 200
    assert r.json()["webhook"]["is_active"] is False

    # Audit logs & CSV export
    r = client.get("/api/audit/logs?limit=10", headers=headers)
    assert r.status_code == 200
    assert r.json()["total"] >= 2

    r = client.get("/api/audit/export", headers=headers)
    assert r.status_code == 200
    assert b"Timestamp (UTC)" in r.content

    # Delete webhook
    r = client.delete(f"/api/webhooks/{hook_id}", headers=headers)
    assert r.status_code == 200
