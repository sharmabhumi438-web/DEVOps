"""Gathers evidence about a failing container: Docker state, recent logs, Prometheus metrics."""
import logging
from typing import Any, Dict, Optional

import requests
from redact import redact, tail

log = logging.getLogger("collector")


def _prom_query(prom_url: str, query: str) -> Optional[float]:
    try:
        r = requests.get(f"{prom_url}/api/v1/query", params={"query": query}, timeout=5)
        r.raise_for_status()
        result = r.json()["data"]["result"]
        return float(result[0]["value"][1]) if result else None
    except Exception as exc:  # noqa: BLE001
        log.debug("Prometheus query failed (%s): %s", query, exc)
        return None


def collect_context(docker_client, container_name: str, prom_url: str, log_lines: int = 60) -> Dict[str, Any]:
    ctx: Dict[str, Any] = {"container_name": container_name, "container": {}, "logs": "", "metrics": {}}

    try:
        c = docker_client.containers.get(container_name)
        state = c.attrs.get("State", {})
        ctx["container"] = {
            "status": c.status,
            "exit_code": state.get("ExitCode"),
            "oom_killed": state.get("OOMKilled", False),
            "restart_count": c.attrs.get("RestartCount", 0),
            "labels": dict(c.labels or {}),
        }
        raw = c.logs(tail=log_lines).decode("utf-8", errors="replace")
        ctx["logs"] = redact(tail(raw, max_lines=log_lines))
    except Exception as exc:  # noqa: BLE001
        ctx["container"] = {"status": "unknown", "error": str(exc)}

    selector = f'container_name="{container_name}"'
    ctx["metrics"] = {
        "up": _prom_query(prom_url, f"up{{{selector}}}"),
        "error_rate_5xx_per_s": _prom_query(
            prom_url, f'sum(rate(http_requests_total{{{selector},status=~"5.."}}[1m]))'
        ),
        "request_rate_per_s": _prom_query(prom_url, f"sum(rate(http_requests_total{{{selector}}}[1m]))"),
        "p95_latency_s": _prom_query(
            prom_url,
            f"histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{{{selector}}}[1m])))",
        ),
    }
    return ctx
