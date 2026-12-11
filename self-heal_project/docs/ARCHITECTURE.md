# Architecture & Design Decisions

## 1. Components

| Component | Image / Source | Role |
|---|---|---|
| `aiops-demo-app` | built from `app/` | Workload to protect. Exposes `/metrics`, `/health`, `/work`, chaos endpoints. Label `aiops.remediate=true`. `restart = "no"` so only the AI pipeline heals it. |
| `aiops-prometheus` | `prom/prometheus:v2.54.1` | Scrapes app every 5 s; evaluates `alert_rules.yml`. Config rendered by Terraform. |
| `aiops-alertmanager` | `prom/alertmanager:v0.27.0` | Routes alerts to the responder webhook. |
| `aiops-ai-responder` | built from `responder/` | Orchestrates collect → analyse → remediate → report. |
| `aiops-grafana` | `grafana/grafana:11.2.0` | Dashboard + datasource provisioned as code. |

All containers share one user-defined Docker network (`aiops-net`) and resolve each other by container name.

## 2. Incident lifecycle

1. **Detect** – `up{job="demo-app"} == 0 for 10s` (`DemoAppDown`) or 5xx ratio > 50 % for 15 s (`HighErrorRate`).
2. **Route** – Alertmanager `POST /webhook` (JSON). Responder returns `202` immediately and works in a thread pool (LLM calls are slow; Alertmanager shouldn't block).
3. **Collect** (`collector.py`) – container status, exit code, OOM flag, last 60 log lines (redacted), four Prometheus metrics (`up`, 5xx rate, request rate, p95 latency).
4. **Analyse** (`analyzer.py`) – prompt → LLM in JSON mode → parse → validate. Any invalid field degrades to the safe value (`escalate`). If the LLM is unreachable or returns junk, `heuristic_analysis()` decides.
5. **Remediate** (`remediation.py`) – see guard rails below.
6. **Report** (`reporter.py`) – `reports/<id>.md` + `.json`; optional GitHub issue when a human is needed.

## 3. Guard-rail design (the important part)

> *The model proposes, deterministic code disposes.*

| Threat | Control | Test |
|---|---|---|
| LLM hallucinates a destructive action | Output validated against `ALLOWED_ACTIONS`; executor has its own allow-list (`EXECUTABLE_ACTIONS`) | `test_normalize_rejects_dangerous_action`, `test_non_allowlisted_action_blocked` |
| Prompt injection via log content | Logs delimited as untrusted data; system prompt forbids following them; action space is closed so injection can't widen it | `test_prompt_injection_in_logs_cannot_widen_action_space` |
| Restart loop / flapping | Per-container cooldown + max actions per window | `test_cooldown_prevents_restart_loop`, `test_max_actions_per_window` |
| Blast radius (wrong container) | Opt-in label `aiops.remediate=true` | `test_unlabeled_container_is_protected` |
| Secret leakage to LLM/reports | `redact.py` on logs before analysis | `test_secrets_are_redacted_in_reports` |
| Trust-building rollout | `DRY_RUN` mode | `test_dry_run_mode` |
| LLM outage | Heuristic fallback, `chat()` never raises | `test_analyze_falls_back_when_llm_unavailable` |

### Residual risk
The responder mounts `/var/run/docker.sock`, which is effectively root on the host. Acceptable for a local lab, **not** for production. Production options: `tecnativa/docker-socket-proxy` with only `POST /containers/*/restart` allowed, or move to Kubernetes with a namespaced Role limited to `delete pods`.

## 4. Terraform design

- **Single provider** (`kreuzwerker/docker`) → free, no account, reproducible anywhere Docker runs.
- **Config-as-templates**: `templatefile()` injects container names/targets into Prometheus/Alertmanager/Grafana configs, and `upload {}` blocks push the rendered files into the containers. Result: no host bind-mount paths, works with remote Docker daemons, and changing a template triggers a rolling replace.
- **Change detection for images**: `triggers.src_hash` = SHA-1 of every file in the build context, so `terraform apply` rebuilds only when source changes.
- **Validated inputs**: `llm_provider` uses a `validation` block; secrets are `sensitive = true`.
- **Naming** derived from a single `project_name` local → multiple copies can coexist in one Docker host.
- **State** is local and git-ignored (it contains the token if you set one). For teams: Terraform Cloud free tier or an S3-compatible backend.

## 5. CI/CD design

- `ci.yml` has four parallel-ish jobs; `docker-build` depends on tests passing; images are built with Buildx + GHA cache.
- `ai-failure-analysis.yml` is triggered by `workflow_run`, which executes in the context of the **default branch** with a write-capable token. It never checks out or executes PR code, so a malicious PR can't hijack it. It only *reads* logs (as data, redacted, delimited) and writes a comment.
- Least privilege: `permissions:` block lists exactly `actions: read, contents: read, issues: write, pull-requests: write, models: read`.

## 6. Trade-offs & alternatives considered

| Decision | Alternative | Why this |
|---|---|---|
| Docker provider | AWS/GCP free tier | No credit card, no surprise bills, anyone can reproduce in 5 min |
| Ollama + GitHub Models | OpenAI/Anthropic API | Free, and local option keeps logs private |
| Webhook responder service | Lambda / Argo Events | Keeps the lab self-contained; logic ports directly to a function |
| Heuristic fallback | LLM-only | Incident tooling must not depend on a third-party model being reachable |
| Small 3B model default | Larger model | Runs on a laptop; the guard rails matter more than model IQ |
