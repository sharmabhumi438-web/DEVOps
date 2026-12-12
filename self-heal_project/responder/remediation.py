"""Guard-railed remediation. The LLM only *recommends*; this module decides whether it is allowed."""
import logging
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict

log = logging.getLogger("remediation")

EXECUTABLE_ACTIONS = {"restart_container"}  # strict allowlist


class Remediator:
    def __init__(self, docker_client, label_key: str = "aiops.remediate", dry_run: bool = False,
                 cooldown_seconds: int = 120, max_actions: int = 3, window_seconds: int = 600,
                 clock: Callable[[], float] = time.time):
        self.docker = docker_client
        self.label_key = label_key
        self.dry_run = dry_run
        self.cooldown = cooldown_seconds
        self.max_actions = max_actions
        self.window = window_seconds
        self.clock = clock
        self._history: Dict[str, Deque[float]] = defaultdict(deque)

    def _result(self, action, status, reason):
        return {"action": action, "status": status, "executed": status == "executed", "reason": reason}

    def execute(self, container_name, action: str) -> dict:
        if action in ("none", "escalate"):
            return self._result(action, "skipped", f"Action '{action}' requires no automated change.")
        if action not in EXECUTABLE_ACTIONS:
            return self._result(action, "blocked", "Action is not in the allowlist.")
        if not container_name:
            return self._result(action, "blocked", "Alert carries no container_name label.")

        try:
            container = self.docker.containers.get(container_name)
        except Exception as exc:  # noqa: BLE001
            return self._result(action, "failed", f"Container lookup failed: {exc}")

        if (container.labels or {}).get(self.label_key) != "true":
            return self._result(action, "blocked", f"Container lacks opt-in label {self.label_key}=true.")

        now = self.clock()
        history = self._history[container_name]
        while history and now - history[0] > self.window:
            history.popleft()
        if history and now - history[-1] < self.cooldown:
            return self._result(action, "blocked", f"Cooldown active ({self.cooldown}s) - avoiding restart loop.")
        if len(history) >= self.max_actions:
            return self._result(action, "blocked", "Max automated actions reached in window - escalate to a human.")

        if self.dry_run:
            return self._result(action, "dry_run", "DRY_RUN enabled; no change made.")

        try:
            container.restart(timeout=10)
            history.append(now)
            return self._result(action, "executed", f"Container {container_name} restarted.")
        except Exception as exc:  # noqa: BLE001
            return self._result(action, "failed", f"Restart failed: {exc}")
