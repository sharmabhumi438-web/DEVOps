# Rendered by Terraform (templatefile) - see terraform/containers.tf
route:
  receiver: ai-responder
  group_by: [alertname, container_name]
  group_wait: 0s
  group_interval: 30s
  repeat_interval: 1m

receivers:
  - name: ai-responder
    webhook_configs:
      - url: "http://${responder_target}/webhook"
        send_resolved: false
