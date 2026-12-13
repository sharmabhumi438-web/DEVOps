variable "docker_host" {
  description = "Docker daemon endpoint. Windows (Docker Desktop): npipe:////./pipe/docker_engine"
  type        = string
  default     = "unix:///var/run/docker.sock"
}

variable "docker_socket_path" {
  description = "Path of the Docker socket on the host, mounted into the AI responder"
  type        = string
  default     = "/var/run/docker.sock"
}

variable "project_name" {
  description = "Prefix for every resource name. Also used as the Docker network name."
  type        = string
  default     = "aiops"
}

# ---- ports ----
variable "app_port" {
  type    = number
  default = 8000
}

variable "prometheus_port" {
  type    = number
  default = 9090
}

variable "alertmanager_port" {
  type    = number
  default = 9093
}

variable "grafana_port" {
  type    = number
  default = 3000
}

variable "responder_port" {
  type    = number
  default = 5001
}

# ---- AI configuration (all options are free) ----
variable "llm_provider" {
  description = "ollama | github_models | none"
  type        = string
  default     = "ollama"

  validation {
    condition     = contains(["ollama", "github_models", "none"], var.llm_provider)
    error_message = "llm_provider must be one of: ollama, github_models, none."
  }
}

variable "ollama_url" {
  description = "Ollama endpoint as seen from INSIDE the responder container"
  type        = string
  default     = "http://host.docker.internal:11434"
}

variable "ollama_model" {
  type    = string
  default = "llama3.2:3b"
}

variable "github_token" {
  description = "Optional. Needed for llm_provider=github_models (models:read) and for auto-creating GitHub issues."
  type        = string
  default     = ""
  sensitive   = true
}

variable "github_repository" {
  description = "Optional 'owner/repo' where escalation issues are opened"
  type        = string
  default     = ""
}

# ---- safety ----
variable "dry_run" {
  description = "If true the responder analyses and reports but never changes anything"
  type        = bool
  default     = false
}

variable "cooldown_seconds" {
  description = "Minimum seconds between automated restarts of the same container (restart-loop protection)"
  type        = number
  default     = 30
}

variable "grafana_admin_password" {
  description = "Local-only demo credential"
  type        = string
  default     = "admin"
  sensitive   = true
}
