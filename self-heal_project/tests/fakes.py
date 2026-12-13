"""Tiny fakes so tests never need a Docker daemon."""


class FakeContainer:
    def __init__(self, name="aiops-demo-app", status="exited", labels=None, logs=b"", exit_code=1, oom=False):
        self.name, self.status = name, status
        self.labels = {"aiops.remediate": "true"} if labels is None else labels
        self.attrs = {"State": {"ExitCode": exit_code, "OOMKilled": oom}, "RestartCount": 0}
        self._logs = logs
        self.restarted = False

    def logs(self, tail=60):
        return self._logs

    def restart(self, timeout=10):
        self.restarted = True
        self.status = "running"


class FakeDocker:
    def __init__(self, *containers):
        self.containers = self
        self._by_name = {c.name: c for c in containers}

    def get(self, name):
        if name not in self._by_name:
            raise KeyError(name)
        return self._by_name[name]
