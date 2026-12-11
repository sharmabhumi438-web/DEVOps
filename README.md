# 🤖 AIOps Self-Healing Platform

> **Terraform-provisioned observability stack where an LLM triages production alerts and safely auto-remediates them, plus an AI assistant that explains failed CI pipelines.**
> 100% free tooling. Runs on your laptop. Zero cloud bills.

[![CI](https://github.com/<YOUR_USER>/aiops-self-healing-platform/actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
![Terraform](https://img.shields.io/badge/IaC-Terraform-7B42BC)
![Docker](https://img.shields.io/badge/Containers-Docker-2496ED)
![Prometheus](https://img.shields.io/badge/Monitoring-Prometheus-E6522C)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 1. What problem does it solve?

On-call engineers lose time on repetitive incidents: *read the alert → find the container → read logs → decide → restart → write it up.*
This project automates that loop **with guard rails** and uses AI where it adds value (log reasoning, summarisation), not where determinism is needed (executing changes).

| Capability | How |
|---|---|
| **Infrastructure as Code** | Terraform builds images, network, 5 containers, and *renders their config files from templates* |
| **Observability** | Prometheus (metrics + alert rules), Alertmanager (routing), Grafana (auto-provisioned dashboard) |
| **AI incident response** | Alert → webhook → collect logs/metrics → LLM root-cause analysis → guard-railed fix → Markdown/JSON report |
| **AI in CI/CD** | When CI fails, an LLM reads the failed job log and comments on the PR / opens an issue with root cause + fix |
| **DevSecOps** | Trivy (vuln + secret + IaC misconfig), Dependabot, secret redaction before LLM calls, non-root app image |
| **Graceful degradation** | No LLM available? Rule-based analysis takes over. Platform never depends on AI being up. |

## 2. Architecture

```mermaid
flowchart LR
  subgraph Terraform["terraform apply provisions everything below"]
    APP["demo-app<br/>Flask + /metrics<br/>(label aiops.remediate=true)"]
    PROM["Prometheus<br/>scrape + alert rules"]
    AM["Alertmanager"]
    RESP["AI Responder<br/>(Flask)"]
    GRAF["Grafana<br/>auto dashboard"]
  end
  LLM[("LLM<br/>Ollama (local) or<br/>GitHub Models (free)")]
  DOCKER[["Docker API<br/>(socket)"]]
  REP[/"reports/*.md, *.json"/]
  GH[("GitHub Issue<br/>(optional)")]

  APP -- "/metrics" --> PROM
  PROM -- "firing alert" --> AM
  AM -- "POST /webhook" --> RESP
  RESP -- "1. logs + state" --> DOCKER
  RESP -- "2. metrics" --> PROM
  RESP -- "3. analyse (redacted)" --> LLM
  RESP -- "4. restart (allow-listed)" --> DOCKER
  RESP --> REP
  RESP -. "if human needed" .-> GH
  PROM --> GRAF
```

```mermaid
flowchart LR
  PUSH["git push / PR"] --> CI["CI workflow<br/>ruff · pytest · terraform validate<br/>Trivy · docker build"]
  CI -- "fails" --> AI["AI Failure Analysis workflow<br/>scripts/ci_failure_analyzer.py"]
  AI --> LLM2[("GitHub Models<br/>free tier")]
  AI --> OUT["PR comment or Issue<br/>root cause + fix"]
```

More detail (design decisions, threat model, trade-offs): [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## 3. Repository layout

```
aiops-self-healing-platform/
├── app/                      # Sample microservice (Flask) with Prometheus metrics + chaos endpoints
│   ├── main.py  Dockerfile  requirements.txt
├── responder/                # The AI incident responder (the "brain")
│   ├── server.py             #   Flask webhook + orchestration  (collect → analyze → remediate → report)
│   ├── collector.py          #   Docker logs/state + Prometheus queries
│   ├── analyzer.py           #   Prompting, JSON validation, rule-based fallback
│   ├── llm_client.py         #   Ollama / GitHub Models client (never raises)
│   ├── remediation.py        #   Guard rails: allow-list, opt-in label, cooldown, dry-run
│   ├── reporter.py           #   Markdown/JSON reports + optional GitHub issue
│   ├── redact.py             #   Secret scrubbing before any LLM call
│   ├── config.py  Dockerfile  requirements.txt
├── monitoring/               # Config *templates/files* consumed by Terraform
│   ├── prometheus/           #   prometheus.yml.tpl, alert_rules.yml
│   ├── alertmanager/         #   alertmanager.yml.tpl
│   └── grafana/provisioning/ #   datasource + dashboard
├── terraform/                # Infrastructure as Code
│   ├── versions.tf  variables.tf  main.tf  containers.tf  outputs.tf  terraform.tfvars.example
├── scripts/
│   ├── ci_failure_analyzer.py  # AI CI-log analysis (used by GitHub Actions; also runs locally)
│   └── demo.sh                 # One-command chaos demo
├── tests/                    # 31 unit tests (no Docker or internet required)
├── .github/workflows/        # ci.yml, ai-failure-analysis.yml  (+ dependabot.yml)
├── docs/                     # ARCHITECTURE.md, RESUME_GUIDE.md
├── Makefile  pytest.ini  ruff.toml  requirements-dev.txt  .env.example
└── reports/                  # Incident reports land here (git-ignored)
```

### How the files connect

```
terraform/containers.tf ──templatefile()──▶ monitoring/prometheus/prometheus.yml.tpl     ─▶ Prometheus
                        ──templatefile()──▶ monitoring/alertmanager/alertmanager.yml.tpl ─▶ Alertmanager ──webhook──▶ responder/server.py
                        ──file()──────────▶ monitoring/prometheus/alert_rules.yml
                        ──build───────────▶ app/Dockerfile , responder/Dockerfile
                        ──env vars────────▶ responder/config.py + responder/llm_client.py
.github/workflows/ai-failure-analysis.yml ──▶ scripts/ci_failure_analyzer.py ──imports──▶ responder/llm_client.py + redact.py
```

## 4. Tech stack (all free)

| Layer | Tool | Cost |
|---|---|---|
| IaC | Terraform ≥ 1.5 (or OpenTofu) + `kreuzwerker/docker` provider | Free |
| Runtime | Docker (Desktop or Engine) | Free |
| Monitoring | Prometheus, Alertmanager, Grafana OSS | Free |
| AI (option A) | **Ollama** + `llama3.2:3b`, local on your machine | Free, offline |
| AI (option B) | **GitHub Models** free tier (`openai/gpt-4o-mini`) | Free (rate-limited) |
| AI (option C) | `none` → rule-based fallback | Free |
| CI/CD | GitHub Actions (free for public repos) | Free |
| Security | Trivy, Dependabot | Free |
| Language | Python 3.12 (Flask, requests, docker SDK, pytest, ruff) | Free |

## 5. Prerequisites

- **Docker** running (`docker ps` works)
- **Terraform** ≥ 1.5 ([install](https://developer.hashicorp.com/terraform/install)) — or OpenTofu: `make TF=tofu ...`
- **make**, **curl**, **bash** (Windows: use **WSL2**)
- *Optional but recommended:* **Ollama** ([ollama.com](https://ollama.com)) for real AI analysis
- *Optional:* Python 3.12 to run the unit tests locally

## 6. Quick start

```bash
# 0. Get the code
git clone https://github.com/<YOUR_USER>/aiops-self-healing-platform.git
cd aiops-self-healing-platform

# 1. (Recommended) install the free local LLM
ollama serve &            # skip if the Ollama app is already running
make ollama-pull          # downloads llama3.2:3b (~2 GB)

# 2. Configure
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
#    edit llm_provider if you don't use Ollama ("github_models" or "none")

# 3. Build + deploy the whole platform
make tf-init
make up                   # = terraform apply -auto-approve

# 4. Watch it heal itself
make demo
```

After `make up`, open:

| Service | URL |
|---|---|
| Demo app | http://localhost:8000 |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |
| Grafana | http://localhost:3000  (`admin` / `admin`) → *AIOps* folder |
| AI responder | http://localhost:5001/health , `/incidents` |

Tear down: `make down`

### What `make demo` does

1. Starts background traffic against the app.
2. **Scenario 1 – crash:** `POST /chaos/crash` kills the process → `DemoAppDown` fires (~10 s) → responder reads the exit code and logs → LLM says *restart* → guard rails approve → container restarted → app healthy.
3. **Scenario 2 – 500 errors:** `POST /chaos/errors` makes every request fail → `HighErrorRate` fires (~15 s) → same pipeline → restart clears the bad state.
4. Prints the incidents; full write-ups are in `./reports/*.md`.

Follow along live: `make logs`

Manual poking:
```bash
curl -X POST localhost:8000/chaos/crash
curl -X POST "localhost:8000/chaos/errors?enable=true"
curl localhost:5001/incidents
cat reports/*.md
```

## 7. AI configuration

| `llm_provider` | Setup | Notes |
|---|---|---|
| `ollama` (default) | Install Ollama, `make ollama-pull` | Fully local; private; no rate limits |
| `github_models` | Set `github_token` in `terraform.tfvars` (PAT with *models: read*) | Free tier; data goes to GitHub/OpenAI |
| `none` | nothing | Deterministic rules only — still fully functional |

The responder's `/health` endpoint reports which provider is active. Reports state whether each decision came from `llm:<provider>` or `heuristic`.

## 8. Safety design (why you can trust it with `docker restart`)

LLMs hallucinate and logs can contain prompt-injection. So **the model only recommends; code decides**:

1. **Strict action allow-list** – only `restart_container` can ever execute. Anything else from the model becomes `escalate`.
2. **Opt-in label** – containers must carry `aiops.remediate=true` (set in Terraform).
3. **Cooldown + rate limit** – no restart loops; after N actions in a window it stops and escalates to a human.
4. **Dry-run mode** – `dry_run = true` analyses and reports but changes nothing.
5. **Secret redaction** – tokens/passwords scrubbed from logs before they reach an LLM or a report.
6. **Untrusted-data framing** – logs are delimited and the system prompt tells the model to ignore instructions inside them.
7. **Human in the loop** – escalations (and blocked/failed fixes) open a GitHub issue if configured.
8. **Fail-safe** – LLM down or returns junk → deterministic fallback; never crashes the pipeline.

Known trade-off: the responder mounts the Docker socket (root-equivalent). Mitigated by items 1-3; for production use a socket proxy or run on Kubernetes with RBAC (see *Roadmap*).

## 9. CI/CD (GitHub Actions)

| Workflow | Trigger | Does |
|---|---|---|
| `ci.yml` | push / PR | ruff lint · pytest · `terraform fmt/validate` · Trivy fs scan (vulns, secrets, IaC misconfig) · docker build + Trivy image scan |
| `ai-failure-analysis.yml` | CI finished **and failed** | Fetches failed job logs → LLM (GitHub Models) → PR comment or `ci-failure` issue |

No secrets to configure: it uses the built-in `GITHUB_TOKEN`.

**See the AI analyzer in action:**
```bash
git checkout -b break-ci
echo "def test_boom(): assert 1 == 2" >> tests/test_app.py
git commit -am "test: intentionally break CI" && git push -u origin break-ci
# open a PR → CI fails → within ~1 min a comment with root cause + fix appears
```
Try it offline too:
```bash
LLM_PROVIDER=ollama python scripts/ci_failure_analyzer.py --log-file some_failed_build.log
```

## 10. Development

```bash
make install     # pip install -r requirements-dev.txt
make check       # ruff + terraform fmt -check + pytest  (same as CI)
```
Tests use fakes for Docker and the LLM, so they run in under a second with no daemon and no internet. They cover guard rails, prompt-injection handling, redaction, the full webhook→report pipeline, and the CI log analyzer.

## 11. Configuration reference (Terraform variables)

| Variable | Default | Purpose |
|---|---|---|
| `llm_provider` | `ollama` | `ollama` \| `github_models` \| `none` |
| `ollama_url` / `ollama_model` | `http://host.docker.internal:11434` / `llama3.2:3b` | Local LLM endpoint & model |
| `github_token` / `github_repository` | `""` | GitHub Models auth and escalation issues |
| `dry_run` | `false` | Analyse only |
| `cooldown_seconds` | `30` | Min gap between restarts of one container |
| `project_name` | `aiops` | Resource-name prefix |
| `*_port` | 8000/9090/9093/3000/5001 | Host ports |
| `docker_host`, `docker_socket_path` | Linux/macOS socket | Override for Windows |

## 12. Troubleshooting

| Symptom | Fix |
|---|---|
| Responder logs `LLM call failed ... Connection refused` | Ollama only listens on localhost by default. Linux: `OLLAMA_HOST=0.0.0.0 ollama serve`. Or set `llm_provider="none"` – it still works. |
| `Cannot connect to the Docker daemon` during `apply` | Start Docker; on Windows set `docker_host = "npipe:////./pipe/docker_engine"` |
| Port already in use | Change the `*_port` variables |
| Alert never fires | Check http://localhost:9090/alerts and `/targets`; the demo app needs traffic for `HighErrorRate` (`make demo` generates it) |
| Responder says `blocked: Cooldown active` | Working as designed. Wait `cooldown_seconds` or lower it |
| `permission denied` on `/var/run/docker.sock` | Run Docker with your user in the `docker` group, or rootful Docker |

## 13. Roadmap / ideas to extend

- Kubernetes variant (kind + Helm, RBAC-scoped ServiceAccount instead of Docker socket)
- Slack/Discord notification via Alertmanager receivers
- RAG over past incident reports so the LLM learns from history
- Post-remediation verification loop (re-query Prometheus, auto-rollback/escalate)
- Remote Terraform state (free Terraform Cloud tier) and multiple environments via workspaces

## 14. Publish this to your GitHub

```bash
git init && git add . && git commit -m "feat: AIOps self-healing platform"
git branch -M main
git remote add origin https://github.com/<YOUR_USER>/aiops-self-healing-platform.git
git push -u origin main
```
Then: repo **Settings → Actions → General → Workflow permissions** → *Read and write* (needed for the AI comment/issue), pin the repo on your profile, add a demo GIF (`make demo` in a terminal), and replace `<YOUR_USER>` / `<YOUR NAME>` placeholders.
See [`docs/RESUME_GUIDE.md`](docs/RESUME_GUIDE.md) for resume bullets and interview talking points.

## License
MIT
