# ---------- shared locals ----------
locals {
  app_name          = "${var.project_name}-demo-app"
  prometheus_name   = "${var.project_name}-prometheus"
  alertmanager_name = "${var.project_name}-alertmanager"
  grafana_name      = "${var.project_name}-grafana"
  responder_name    = "${var.project_name}-ai-responder"
  repo_root         = abspath("${path.module}/..")
}

# ---------- network ----------
resource "docker_network" "aiops" {
  name = "${var.project_name}-net"
}

# ---------- images: built locally ----------
resource "docker_image" "app" {
  name = "${var.project_name}-demo-app:latest"

  build {
    context = "${path.module}/../app"
    tag     = ["${var.project_name}-demo-app:latest"]
  }

  # rebuild whenever any file in ./app changes
  triggers = {
    src_hash = sha1(join("", [
      for f in sort(fileset("${path.module}/../app", "**")) :
      filesha1("${path.module}/../app/${f}")
    ]))
  }
}

resource "docker_image" "responder" {
  name = "${var.project_name}-ai-responder:latest"

  build {
    context = "${path.module}/../responder"
    tag     = ["${var.project_name}-ai-responder:latest"]
  }

  triggers = {
    src_hash = sha1(join("", [
      for f in sort(fileset("${path.module}/../responder", "**")) :
      filesha1("${path.module}/../responder/${f}")
    ]))
  }
}

# ---------- images: pulled (free, public) ----------
resource "docker_image" "prometheus" {
  name         = "prom/prometheus:v2.54.1"
  keep_locally = true
}

resource "docker_image" "alertmanager" {
  name         = "prom/alertmanager:v0.27.0"
  keep_locally = true
}

resource "docker_image" "grafana" {
  name         = "grafana/grafana:11.2.0"
  keep_locally = true
}
