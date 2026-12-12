# Rendered by Terraform (templatefile) - see terraform/containers.tf
global:
  scrape_interval: 5s
  evaluation_interval: 5s

rule_files:
  - /etc/prometheus/alert_rules.yml

alerting:
  alertmanagers:
    - static_configs:
        - targets: ["${alertmanager_target}"]

scrape_configs:
  - job_name: demo-app
    static_configs:
      - targets: ["${app_target}"]
        labels:
          container_name: ${app_container}
  - job_name: prometheus
    static_configs:
      - targets: ["localhost:9090"]
