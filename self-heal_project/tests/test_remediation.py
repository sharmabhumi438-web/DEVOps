from fakes import FakeContainer, FakeDocker
from remediation import Remediator


def make(container, **kw):
    return Remediator(FakeDocker(container), **kw)


def test_restart_executes():
    c = FakeContainer()
    res = make(c).execute(c.name, "restart_container")
    assert res["executed"] and c.restarted


def test_dry_run_does_not_restart():
    c = FakeContainer()
    res = make(c, dry_run=True).execute(c.name, "restart_container")
    assert res["status"] == "dry_run" and not c.restarted


def test_unlabeled_container_is_protected():
    c = FakeContainer(labels={})
    res = make(c).execute(c.name, "restart_container")
    assert res["status"] == "blocked" and not c.restarted


def test_non_allowlisted_action_blocked():
    c = FakeContainer()
    assert make(c).execute(c.name, "stop_container")["status"] == "blocked"


def test_escalate_is_never_executed():
    c = FakeContainer()
    assert make(c).execute(c.name, "escalate")["status"] == "skipped"


def test_missing_container_label_in_alert_blocked():
    c = FakeContainer()
    assert make(c).execute(None, "restart_container")["status"] == "blocked"


def test_cooldown_prevents_restart_loop():
    now = [1000.0]
    c = FakeContainer()
    r = make(c, cooldown_seconds=60, clock=lambda: now[0])
    assert r.execute(c.name, "restart_container")["executed"]
    now[0] += 10
    assert r.execute(c.name, "restart_container")["status"] == "blocked"
    now[0] += 60
    assert r.execute(c.name, "restart_container")["executed"]


def test_max_actions_per_window():
    now = [0.0]
    c = FakeContainer()
    r = make(c, cooldown_seconds=1, max_actions=2, window_seconds=1000, clock=lambda: now[0])
    for _ in range(2):
        now[0] += 5
        assert r.execute(c.name, "restart_container")["executed"]
    now[0] += 5
    assert "Max automated actions" in r.execute(c.name, "restart_container")["reason"]
