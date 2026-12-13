import main


def client():
    return main.app.test_client()


def test_health_ok():
    r = client().get("/health")
    assert r.status_code == 200 and r.json["status"] == "healthy"


def test_error_mode_roundtrip():
    c = client()
    assert c.get("/work").status_code == 200
    c.post("/chaos/errors?enable=true")
    assert c.get("/work").status_code == 500
    c.post("/chaos/errors?enable=false")
    assert c.get("/work").status_code == 200


def test_metrics_exposed():
    c = client()
    c.get("/work")
    body = c.get("/metrics").data.decode()
    assert "http_requests_total" in body
    assert "http_request_duration_seconds_bucket" in body
