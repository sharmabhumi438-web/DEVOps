"""AI incident responder: receives Alertmanager webhooks and runs
collect -> analyze (LLM) -> guard-railed remediate -> report."""
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, Optional

import analyzer
import llm_client
from collector import collect_context
from config import Config
from flask import Flask, jsonify, request
from remediation import Remediator
from reporter import create_github_issue, list_incidents, write_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("responder")


class IncidentHandler:
    def __init__(self, config: Config, docker_client, chat_fn: Callable = llm_client.chat):
        self.cfg = config
        self.docker = docker_client
        self.chat_fn = chat_fn
        self.remediator = Remediator(
            docker_client, config.remediation_label, config.dry_run,
            config.cooldown_seconds, config.max_actions_per_window, config.window_seconds,
        )

    def handle(self, alert: Dict[str, Any]) -> Dict[str, Any]:
        labels, ann = alert.get("labels", {}), alert.get("annotations", {})
        name = labels.get("alertname", "UnknownAlert")
        container = labels.get("container_name")
        alert_info = {"name": name, "severity": labels.get("severity"), "summary": ann.get("summary", "")}

        ctx = collect_context(self.docker, container, self.cfg.prometheus_url) if container else {
            "container": {}, "logs": "", "metrics": {}}
        analysis = analyzer.analyze(alert_info, ctx, self.chat_fn)
        remediation = self.remediator.execute(container, analysis["recommended_action"])

        incident = {
            "id": f"{time.strftime('%Y%m%dT%H%M%S')}-{name}",
            "alert": alert_info, "container": container,
            "context": ctx, "analysis": analysis, "remediation": remediation,
        }
        path = write_report(self.cfg.reports_dir, incident)
        log.info("Incident %s: action=%s status=%s source=%s -> %s", incident["id"],
                 remediation["action"], remediation["status"], analysis["source"], path)

        if remediation["status"] in ("failed", "blocked") or analysis["recommended_action"] == "escalate":
            url = create_github_issue(self.cfg.github_token, self.cfg.github_repository, incident)
            if url:
                incident["issue_url"] = url
        return incident


def create_app(config: Optional[Config] = None, handler: Optional[IncidentHandler] = None,
               synchronous: bool = False) -> Flask:
    config = config or Config.from_env()
    if handler is None:
        import docker  # imported lazily so tests don't need a Docker daemon
        handler = IncidentHandler(config, docker.from_env())
    pool = ThreadPoolExecutor(max_workers=2)
    app = Flask(__name__)

    @app.get("/health")
    def health():
        return jsonify(status="ok", dry_run=config.dry_run, llm_provider=llm_client.provider_name())

    @app.post("/webhook")
    def webhook():
        payload = request.get_json(silent=True) or {}
        firing = [a for a in payload.get("alerts", []) if a.get("status") == "firing"]
        for alert in firing:
            if synchronous:
                handler.handle(alert)
            else:  # Alertmanager expects a fast reply; LLM calls can be slow
                pool.submit(_safe, handler, alert)
        return jsonify(accepted=len(firing)), 202

    @app.get("/incidents")
    def incidents():
        return jsonify(list_incidents(config.reports_dir))

    return app


def _safe(handler: IncidentHandler, alert: Dict[str, Any]) -> None:
    try:
        handler.handle(alert)
    except Exception:  # noqa: BLE001
        log.exception("Unhandled error while processing alert")


if __name__ == "__main__":
    from waitress import serve

    cfg = Config.from_env()
    log.info("AI responder starting on :%s (dry_run=%s, llm=%s)", cfg.port, cfg.dry_run, llm_client.provider_name())
    serve(create_app(cfg), host="0.0.0.0", port=cfg.port)
