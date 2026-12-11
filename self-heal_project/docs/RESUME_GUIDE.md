# Using this project on your resume

## Project title
**AIOps Self-Healing Platform** — Terraform · Docker · Prometheus · Python · GitHub Actions · LLM (Ollama / GitHub Models)
`github.com/<you>/aiops-self-healing-platform`

## Resume bullets (pick 3–4, keep the numbers honest — measure them yourself with `make demo`)
- Provisioned a 5-service observability and incident-response stack (Prometheus, Alertmanager, Grafana, app, AI responder) entirely with **Terraform**, rendering configs via `templatefile()` and detecting image changes with content hashes; deployable with one command at **$0** cost.
- Built an **AI-driven incident responder** (Python/Flask) that consumes Alertmanager webhooks, gathers container logs and Prometheus metrics, performs LLM root-cause analysis, and auto-remediates — cutting simulated MTTR from manual minutes to **~<N> seconds** (measured).
- Designed **safety guard rails** for LLM-initiated actions: closed action allow-list, opt-in resource labels, cooldown/rate limiting, dry-run mode, secret redaction and prompt-injection-resistant prompting; covered by **31 automated tests**.
- Implemented **CI/CD with GitHub Actions** (lint, tests, `terraform validate`, Trivy IaC/secret/image scans, Docker builds) plus an **AI log-analysis workflow** that comments root cause and fix suggestions on failed PRs using GitHub Models.
- Engineered graceful degradation: provider-agnostic LLM client (Ollama/GitHub Models) with deterministic fallback so incident response never depends on model availability.

## 60-second pitch
"On-call toil is mostly repeating the same triage loop. I built a platform where Prometheus alerts hit an AI responder that reads logs and metrics, explains the root cause, and restarts the service if — and only if — the action is on an allow-list, the container has opted in, and a cooldown allows it. Everything is Terraform, everything runs free on a laptop, and a second workflow uses the same LLM client to explain failed CI runs on pull requests."

## Likely interview questions → where to point
| Question | Answer / file |
|---|---|
| "How do you stop the LLM from doing something dangerous?" | `remediation.py`, `analyzer.normalize()`, tests in `tests/test_remediation.py` |
| "What if the LLM is down or wrong?" | `analyzer.heuristic_analysis()`, `llm_client.chat()` never raises |
| "How would you productionise this?" | Docker socket → socket-proxy or Kubernetes RBAC; remote TF state; Slack receiver; SLO-based alerts |
| "Why Terraform for Docker?" | Same workflow/state/plan semantics as cloud; swap provider to AWS ECS/EKS with the same module layout |
| "How do you secure the CI AI workflow?" | `workflow_run` + default-branch checkout, least-privilege `permissions`, log redaction (`ai-failure-analysis.yml`) |
| "How did you test it without Docker/LLM?" | Fakes in `tests/fakes.py`, injected `chat_fn`, `synchronous` flag in `create_app` |
| "What would you improve?" | Verification loop after remediation, RAG over past incidents, multi-action playbooks with approvals |

## Presentation checklist
- [ ] Record a 30-second terminal GIF of `make demo` and embed it at the top of the README
- [ ] Screenshot of Grafana dashboard dipping and recovering
- [ ] Screenshot of an AI comment on a failed PR
- [ ] Pin the repo; add topics: `terraform devops aiops prometheus github-actions llm sre`
- [ ] Replace `<YOUR_USER>` and `<YOUR NAME>` placeholders; green CI badge visible
