#!/usr/bin/env bash
# End-to-end demo: break the app on purpose and watch the AI responder heal it.
set -euo pipefail

APP="${APP_URL:-http://localhost:8000}"
RESP="${RESPONDER_URL:-http://localhost:5001}"
TIMEOUT="${DEMO_TIMEOUT:-120}"

wait_healthy() {
  local deadline=$((SECONDS + TIMEOUT))
  until curl -fsS "$APP/health" >/dev/null 2>&1; do
    [ $SECONDS -ge $deadline ] && { echo "   FAILED: not healed within ${TIMEOUT}s"; return 1; }
    sleep 3
  done
}

traffic() { while true; do curl -s -o /dev/null "$APP/work" || true; sleep 0.3; done; }

echo "== Pre-flight =="
curl -fsS "$APP/health" && echo
curl -fsS "$RESP/health" && echo

traffic & TRAFFIC_PID=$!
trap 'kill $TRAFFIC_PID 2>/dev/null || true' EXIT

echo; echo "== Scenario 1: process crash =="
curl -s -X POST "$APP/chaos/crash" && echo
echo "   waiting for Prometheus -> Alertmanager -> AI responder -> restart ..."
sleep 5   # let the crash happen first
wait_healthy && echo "   HEALED: app is healthy again"

echo "   (waiting ${COOLDOWN:-30}s + margin so the restart-loop cooldown can expire)"
sleep $(( ${COOLDOWN:-30} + 5 ))

echo; echo "== Scenario 2: 100% HTTP 500s =="
curl -s -X POST "$APP/chaos/errors?enable=true" && echo
echo "   waiting for HighErrorRate alert (cooldown may delay a second restart) ..."
sleep 5
# healthy only once /work stops returning 500
deadline=$((SECONDS + TIMEOUT))
until curl -fsS "$APP/work" >/dev/null 2>&1; do
  [ $SECONDS -ge $deadline ] && { echo "   FAILED: errors persist"; exit 1; }
  sleep 3
done
echo "   HEALED: /work returns 200 again"

echo; echo "== Incidents recorded =="
curl -s "$RESP/incidents"; echo
echo "Reports: ./reports/*.md"
