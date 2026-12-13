import json
import os

from config import Config
from fakes import FakeContainer, FakeDocker
from server import IncidentHandler, create_app

FIRING = {"alerts": [{"status": "firing",
                      "labels": {"alertname": "DemoAppDown", "severity": "critical", "container_name": "aiops-demo-app"},
                      "annotations": {"summary": "down"}}]}


def build(tmp_path, chat_reply=None, **cfg):
    container = FakeContainer(logs=b"Fatal: simulated crash password=hunter2")
    config = Config(reports_dir=str(tmp_path), prometheus_url="http://127.0.0.1:9", **cfg)
    handler = IncidentHandler(config, FakeDocker(container), chat_fn=lambda *a, **k: chat_reply)
    return container, create_app(config, handler, synchronous=True)


def test_full_pipeline_heals_and_writes_report(tmp_path):
    container, app = build(tmp_path)
    r = app.test_client().post("/webhook", json=FIRING)
    assert r.status_code == 202 and r.json["accepted"] == 1
    assert container.restarted
    files = os.listdir(tmp_path)
    assert any(f.endswith(".md") for f in files) and any(f.endswith(".json") for f in files)


def test_secrets_are_redacted_in_reports(tmp_path):
    _, app = build(tmp_path)
    app.test_client().post("/webhook", json=FIRING)
    body = "".join(open(os.path.join(tmp_path, f)).read() for f in os.listdir(tmp_path))
    assert "hunter2" not in body and "[REDACTED]" in body


def test_resolved_alerts_are_ignored(tmp_path):
    container, app = build(tmp_path)
    payload = json.loads(json.dumps(FIRING))
    payload["alerts"][0]["status"] = "resolved"
    assert app.test_client().post("/webhook", json=payload).json["accepted"] == 0
    assert not container.restarted


def test_dry_run_mode(tmp_path):
    container, app = build(tmp_path, dry_run=True)
    app.test_client().post("/webhook", json=FIRING)
    assert not container.restarted


def test_incidents_endpoint(tmp_path):
    _, app = build(tmp_path)
    c = app.test_client()
    c.post("/webhook", json=FIRING)
    data = c.get("/incidents").json
    assert data and data[0]["alert"] == "DemoAppDown"


def test_health(tmp_path):
    _, app = build(tmp_path)
    assert app.test_client().get("/health").json["status"] == "ok"
