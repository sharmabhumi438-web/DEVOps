# ---------- the application being protected ----------
resource "docker_container" "app" {
  name    = local.app_name
  image   = docker_image.app.image_id
  restart = "no" # on purpose: healing is done by the AI responder, not by Docker

  # Opt-in label: the responder refuses to touch containers without it.
  labels {
    label = "aiops.remediate"
    value = "true"
  }

  ports {
    internal = 8000
    external = var.app_port
  }

  networks_advanced {
    name = docker_network.aiops.name
  }
}

# ---------- Prometheus (config rendered from templates) ----------
resource "docker_container" "prometheus" {
  name    = local.prometheus_name
  image   = docker_image.prometheus.image_id
  restart = "unless-stopped"

  command = [
    "--config.file=/etc/prometheus/prometheus.yml",
    "--storage.tsdb.retention.time=2d",
  ]

  upload {
    file = "/etc/prometheus/prometheus.yml"
    content = templatefile("${path.module}/../monitoring/prometheus/prometheus.yml.tpl", {
      alertmanager_target = "${local.alertmanager_name}:9093"
      app_target          = "${local.app_name}:8000"
      app_container       = local.app_name
    })
  }

  upload {
    file    = "/etc/prometheus/alert_rules.yml"
    content = file("${path.module}/../monitoring/prometheus/alert_rules.yml")
  }

  ports {
    internal = 9090
    external = var.prometheus_port
  }

  networks_advanced {
    name = docker_network.aiops.name
  }
}

# ---------- Alertmanager -> AI responder webhook ----------
resource "docker_container" "alertmanager" {
  name    = local.alertmanager_name
  image   = docker_image.alertmanager.image_id
  restart = "unless-stopped"

  upload {
    file = "/etc/alertmanager/alertmanager.yml"
    content = templatefile("${path.module}/../monitoring/alertmanager/alertmanager.yml.tpl", {
      responder_target = "${local.responder_name}:5001"
    })
  }

  ports {
    internal = 9093
    external = var.alertmanager_port
  }

  networks_advanced {
    name = docker_network.aiops.name
  }
}

# ---------- Grafana (auto-provisioned datasource + dashboard) ----------
resource "docker_container" "grafana" {
  name    = local.grafana_name
  image   = docker_image.grafana.image_id
  restart = "unless-stopped"

  env = [
    "GF_SECURITY_ADMIN_PASSWORD=${var.grafana_admin_password}",
    "GF_USERS_ALLOW_SIGN_UP=false",
  ]

  upload {
    file = "/etc/grafana/provisioning/datasources/datasource.yml"
    content = templatefile("${path.module}/../monitoring/grafana/provisioning/datasources/datasource.yml.tpl", {
      prometheus_target = "${local.prometheus_name}:9090"
    })
  }

  upload {
    file    = "/etc/grafana/provisioning/dashboards/dashboard-provider.yml"
    content = file("${path.module}/../monitoring/grafana/provisioning/dashboards/dashboard-provider.yml")
  }

  upload {
    file    = "/etc/grafana/provisioning/dashboards/aiops-overview.json"
    content = file("${path.module}/../monitoring/grafana/provisioning/dashboards/aiops-overview.json")
  }

  ports {
    internal = 3000
    external = var.grafana_port
  }

  networks_advanced {
    name = docker_network.aiops.name
  }
}

# ---------- The AI incident responder ----------
resource "docker_container" "responder" {
  name    = local.responder_name
  image   = docker_image.responder.image_id
  restart = "unless-stopped"

  env = [
    "PROMETHEUS_URL=http://${local.prometheus_name}:9090",
    "LLM_PROVIDER=${var.llm_provider}",
    "OLLAMA_URL=${var.ollama_url}",
    "OLLAMA_MODEL=${var.ollama_model}",
    "GITHUB_TOKEN=${var.github_token}",
    "GITHUB_REPOSITORY=${var.github_repository}",
    "DRY_RUN=${var.dry_run}",
    "COOLDOWN_SECONDS=${var.cooldown_seconds}",
    "REPORTS_DIR=/reports",
  ]

  # Lets the container reach Ollama running on the host (needed on Linux; harmless elsewhere)
  host {
    host = "host.docker.internal"
    ip   = "host-gateway"
  }

  volumes {
    host_path      = var.docker_socket_path
    container_path = "/var/run/docker.sock"
  }

  volumes {
    host_path      = "${local.repo_root}/reports"
    container_path = "/reports"
  }

  ports {
    internal = 5001
    external = var.responder_port
  }

  networks_advanced {
    name = docker_network.aiops.name
  }
}
