"""Persists incident reports (JSON + Markdown) and optionally opens a GitHub issue for human follow-up."""
import json
import logging
import os
from typing import Any, Dict, List, Optional

import requests

log = logging.getLogger("reporter")


def render_markdown(i: Dict[str, Any]) -> str:
    a, r = i["analysis"], i["remediation"]
    metrics = "\n".join(f"- `{k}`: {v}" for k, v in i["context"].get("metrics", {}).items())
    return f"""# Incident {i['id']}: {a['summary']}

| Field | Value |
|---|---|
| Alert | `{i['alert']['name']}` |
| Container | `{i['container']}` |
| Severity | **{a['severity']}** |
| Analysis source | {a['source']} (confidence {a['confidence']:.2f}) |
| Action | `{r['action']}` -> **{r['status']}** |

## Root cause
{a['root_cause']}

## Remediation
{r['reason']}

## Metrics at detection time
{metrics}

## Container state
```json
{json.dumps({k: v for k, v in i['context'].get('container', {}).items() if k != 'labels'}, indent=2)}
```

## Recent logs (redacted)
```
{i['context'].get('logs', '')}
```
"""


def write_report(reports_dir: str, incident: Dict[str, Any]) -> str:
    os.makedirs(reports_dir, exist_ok=True)
    base = os.path.join(reports_dir, incident["id"])
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(incident, f, indent=2, default=str)
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write(render_markdown(incident))
    return base + ".md"


def list_incidents(reports_dir: str, limit: int = 20) -> List[Dict[str, Any]]:
    if not os.path.isdir(reports_dir):
        return []
    files = sorted((f for f in os.listdir(reports_dir) if f.endswith(".json")), reverse=True)[:limit]
    out = []
    for name in files:
        try:
            with open(os.path.join(reports_dir, name), encoding="utf-8") as f:
                data = json.load(f)
            out.append({"id": data["id"], "alert": data["alert"]["name"], "summary": data["analysis"]["summary"],
                        "action": data["remediation"]["action"], "status": data["remediation"]["status"]})
        except (OSError, KeyError, json.JSONDecodeError):
            continue
    return out


def create_github_issue(token: str, repo: str, incident: Dict[str, Any]) -> Optional[str]:
    """Opens an issue when a human is needed (escalation or failed auto-remediation)."""
    if not token or not repo:
        return None
    try:
        r = requests.post(
            f"https://api.github.com/repos/{repo}/issues",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
            json={"title": f"[AIOps] {incident['analysis']['summary']}",
                  "body": render_markdown(incident), "labels": ["incident", "aiops"]},
            timeout=15,
        )
        r.raise_for_status()
        return r.json().get("html_url")
    except Exception as exc:  # noqa: BLE001
        log.warning("GitHub issue creation failed: %s", exc)
        return None
