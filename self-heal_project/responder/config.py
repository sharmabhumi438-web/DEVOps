"""Runtime configuration, read from environment variables (set by Terraform)."""
import os
from dataclasses import dataclass


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Config:
    prometheus_url: str = "http://prometheus:9090"
    reports_dir: str = "/reports"
    dry_run: bool = False
    cooldown_seconds: int = 120
    max_actions_per_window: int = 3
    window_seconds: int = 600
    remediation_label: str = "aiops.remediate"
    github_token: str = ""
    github_repository: str = ""
    port: int = 5001

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            prometheus_url=os.getenv("PROMETHEUS_URL", cls.prometheus_url),
            reports_dir=os.getenv("REPORTS_DIR", cls.reports_dir),
            dry_run=_bool("DRY_RUN", False),
            cooldown_seconds=int(os.getenv("COOLDOWN_SECONDS", cls.cooldown_seconds)),
            max_actions_per_window=int(os.getenv("MAX_ACTIONS_PER_WINDOW", cls.max_actions_per_window)),
            window_seconds=int(os.getenv("WINDOW_SECONDS", cls.window_seconds)),
            remediation_label=os.getenv("REMEDIATION_LABEL", cls.remediation_label),
            github_token=os.getenv("GITHUB_TOKEN", ""),
            github_repository=os.getenv("GITHUB_REPOSITORY", ""),
            port=int(os.getenv("PORT", cls.port)),
        )
