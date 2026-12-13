output "urls" {
  description = "Where to find everything once `terraform apply` finishes"
  value = {
    demo_app     = "http://localhost:${var.app_port}"
    prometheus   = "http://localhost:${var.prometheus_port}"
    alertmanager = "http://localhost:${var.alertmanager_port}"
    grafana      = "http://localhost:${var.grafana_port}  (admin / <grafana_admin_password>)"
    ai_responder = "http://localhost:${var.responder_port}/health"
    incidents    = "http://localhost:${var.responder_port}/incidents"
  }
}

output "try_it" {
  value = "Run: make demo   (or: curl -X POST http://localhost:${var.app_port}/chaos/crash)"
}
