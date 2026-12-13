"""Demo microservice: Prometheus metrics + built-in chaos endpoints.

The chaos endpoints exist so the AIOps platform has something realistic to heal:
  POST /chaos/errors?enable=true|false  -> every /work call returns HTTP 500
  POST /chaos/crash                     -> the process exits with code 1
"""
import logging
import os
import threading
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("demo-app")

app = Flask(__name__)

REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"]
)
LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP request latency in seconds", ["endpoint"]
)
STATE = {"error_mode": False}


@app.before_request
def _start_timer():
    g.start = time.perf_counter()


@app.after_request
def _record_metrics(resp):
    if request.path != "/metrics":
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        REQUESTS.labels(request.method, endpoint, str(resp.status_code)).inc()
        LATENCY.labels(endpoint).observe(time.perf_counter() - g.start)
    return resp


@app.get("/")
def index():
    return jsonify(service="aiops-demo-app", status="ok")


@app.get("/health")
def health():
    return jsonify(status="healthy")


@app.get("/work")
def work():
    if STATE["error_mode"]:
        log.error("DB connection pool exhausted (simulated) - cannot serve /work")
        return jsonify(error="internal error"), 500
    return jsonify(result="done")


@app.post("/chaos/errors")
def chaos_errors():
    enable = request.args.get("enable", "true").lower() == "true"
    STATE["error_mode"] = enable
    log.warning("Chaos: error_mode set to %s", enable)
    return jsonify(error_mode=enable)


@app.post("/chaos/crash")
def chaos_crash():
    def _die():
        time.sleep(0.5)
        log.critical("Fatal: simulated unrecoverable crash triggered via /chaos/crash")
        os._exit(1)

    threading.Thread(target=_die, daemon=True).start()
    return jsonify(status="crashing"), 202


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    from waitress import serve

    port = int(os.getenv("PORT", "8000"))
    log.info("Starting demo app on :%s", port)
    serve(app, host="0.0.0.0", port=port)
