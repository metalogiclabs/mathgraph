#!/usr/bin/env bash
# Sourced only by the disposable COSMOS CI job, after a successful synthetic replay.
# No test credentials or service listener are shipped in the gem.
set -euo pipefail
fixture="$RUNNER_TEMP/mathgraph-recorded-fixture"
MATHGRAPH_QUALIFICATION_FIXTURE="$fixture" PYTHONPATH="$GITHUB_WORKSPACE" \
  python3 -m unittest discover -s "$GITHUB_WORKSPACE/integrations/openc3-cosmos/tests" -p test_real_service.py -v
mapfile -t pins < <(python3 - "$fixture/pins.json" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    p = json.load(f)
for k in ('revision', 'contract', 'head', 'read_token'):
    print(p[k])
PY
)
revision="${pins[0]}"
contract="${pins[1]}"
head="${pins[2]}"
read_token="${pins[3]}"
[[ "$revision" =~ ^[0-9a-f]{40}$ && "$contract" =~ ^[0-9a-f]{64}$ && "$head" =~ ^[0-9a-f]{64}$ && -n "$read_token" ]]
echo "::add-mask::$read_token"
# Only a generated disposable credential; production uses an operator-managed read-only mount.
(umask 077; printf '%s\n' "$read_token" > "$fixture/read-token")
token_file=/tmp/mathgraph-qualification/read-token
# Run the real service only on loopback in the isolated Script Runner container.
runner=$("${compose[@]}" ps -q openc3-cosmos-script-runner-api)
test -n "$runner"
docker exec "$runner" mkdir /tmp/mathgraph-qualification
docker cp "$GITHUB_WORKSPACE/mathgraph_check" "$runner:/tmp/mathgraph-qualification/"
docker cp "$fixture/assurance.sqlite" "$runner:/tmp/mathgraph-qualification/assurance.sqlite"
docker cp "$fixture/read-token" "$runner:$token_file"
rm -f "$fixture/read-token"
docker exec -u 0 "$runner" chmod 0400 "$token_file"
docker exec -u 0 "$runner" chown -R "$(id -u):$(id -g)" /tmp/mathgraph-qualification
docker exec -d -e PYTHONPATH=/tmp/mathgraph-qualification "$runner" python3 -c \
  'import secrets; from mathgraph_check.assurance_service import make_server; make_server("/tmp/mathgraph-qualification/assurance.sqlite", secrets.token_urlsafe(32), host="127.0.0.1", port=18766).serve_forever()'
ready=0
for attempt in $(seq 1 10); do
  if docker exec -e MATHGRAPH_READ_TOKEN_FILE="$token_file" -e MATHGRAPH_REVISION="$revision" \
      -e MATHGRAPH_HEAD="$head" "$runner" python3 -c \
      'import json, os, urllib.request as u; q=u.Request("http://127.0.0.1:18766/api/v1/projects/nyx-frames/branches/main?revision="+os.environ["MATHGRAPH_REVISION"], headers={"Authorization":"Bearer "+open(os.environ["MATHGRAPH_READ_TOKEN_FILE"]).read().strip()}); s=json.load(u.urlopen(q,timeout=2)); assert s["status"]=="PASS" and s["head"]==os.environ["MATHGRAPH_HEAD"]' >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 1
done
test "$ready" = 1
echo "MATHGRAPH_RECORDED_SERVICE READY"

spawn_publisher() {
  cli script spawn MATHGRAPH/procedures/poll_assurance.py \
    MATHGRAPH_URL=http://127.0.0.1:18766 MATHGRAPH_PROJECT=nyx-frames MATHGRAPH_BRANCH=main \
    "MATHGRAPH_REVISION=$revision" "MATHGRAPH_CONTRACT=$contract" "MATHGRAPH_READ_TOKEN_FILE=$token_file" \
    >"$RUNNER_TEMP/mathgraph-publisher-id.log" || return 1
  local id
  id=$(tail -n 1 "$RUNNER_TEMP/mathgraph-publisher-id.log" | tr -d '\r')
  [[ "$id" =~ ^[[:alnum:]_-]+$ ]] || return 1
  printf '%s\n' "$id"
}

read_effective() {
  local expected="$1"
  cli script --wait 60 run MATHGRAPH/procedures/monitor_assurance.py \
    MATHGRAPH_MONITOR_ONCE=1 "MATHGRAPH_REVISION=$revision" "MATHGRAPH_CONTRACT=$contract" \
    | tee "$RUNNER_TEMP/mathgraph-recorded-readback.log" || return 1
  python3 - "$RUNNER_TEMP/mathgraph-recorded-readback.log" "$expected" "$head" <<'PY'
import json, sys
lines = open(sys.argv[1]).read().splitlines()
markers = [json.loads(line.split('MATHGRAPH_EFFECTIVE ', 1)[1]) for line in lines if 'MATHGRAPH_EFFECTIVE ' in line]
if len(markers) != 1:
    raise SystemExit('Expected exactly one independent consumer read')
r = markers[0]
states = [r.get(k) for k in ('STATUS','HOMOGENEOUS','MIXED','FILTERED')]
if sys.argv[2] == 'PASS':
    ok = states == [1,1,1,1] and r.get('HEAD') == sys.argv[3] and r.get('REASON') == 'RECORDED_NOT_LIVE'
elif sys.argv[2] == 'CREDENTIAL_MISSING':
    ok = states == [0,0,0,0] and r.get('HEAD') == '' and r.get('REASON') == 'NO_CURRENT_EVIDENCE'
elif sys.argv[2] == 'STALE':
    ok = states == [0,0,0,0] and r.get('HEAD') == '' and r.get('REASON') == 'PUBLISHER_STALE'
else:
    ok = states == [0,0,0,0] and r.get('HEAD') == ''
if not ok or r.get('OUTCOME') != 'UNRESOLVED' or r.get('lease_seconds') != 30:
    raise SystemExit('Unexpected effective assurance state: '+str(r))
PY
    local code=$?
    if [[ "$code" == 0 ]]; then
        grep 'MATHGRAPH_EFFECTIVE ' "$RUNNER_TEMP/mathgraph-recorded-readback.log" >> "$RUNNER_TEMP/mathgraph-recorded-receipt.log"
    fi
    return "$code"
}

await_pass() {
  local attempt
  for attempt in $(seq 1 8); do
    if read_effective PASS; then return 0; fi
    sleep 2
  done
  return 1
}

# Keep one real browser session across the installed recorded lifecycle.
control="$RUNNER_TEMP/mathgraph-recorded-browser-control"
mkdir -p "$control"
MATHGRAPH_BROWSER_CONTROL="$control" MATHGRAPH_TEST_REVISION="$revision" \
  MATHGRAPH_TEST_CONTRACT="$contract" MATHGRAPH_TEST_HEAD="$head" \
  python3 "$GITHUB_WORKSPACE/integrations/openc3-cosmos/tests/qualify_recorded_browser.py" \
  >"$RUNNER_TEMP/mathgraph-recorded-browser.log" 2>&1 &
browser_pid=$!
trap 'kill "$browser_pid" 2>/dev/null || true' EXIT
browser_stage() {
  local stage="$1" expected="$2" attempt
  touch "$control/$stage.request"
  for attempt in $(seq 1 120); do
    if [[ -f "$control/$stage.ack" ]]; then
      grep -Fx "$expected" "$control/$stage.ack"
      return 0
    fi
    if ! kill -0 "$browser_pid" 2>/dev/null; then
      cat "$RUNNER_TEMP/mathgraph-recorded-browser.log"
      return 1
    fi
    sleep 1
  done
  cat "$RUNNER_TEMP/mathgraph-recorded-browser.log"
  return 1
}
spawn_console() {
  cli script spawn MATHGRAPH/procedures/console_monitor.py \
    "MATHGRAPH_REVISION=$revision" "MATHGRAPH_CONTRACT=$contract" \
    >"$RUNNER_TEMP/mathgraph-console-id.log" || return 1
  local id
  id=$(tail -n 1 "$RUNNER_TEMP/mathgraph-console-id.log" | tr -d '\r')
  [[ "$id" =~ ^[[:alnum:]_-]+$ ]] || return 1
  printf '%s\n' "$id"
}

read_effective EMPTY
browser_stage EMPTY UNKNOWN
echo "MATHGRAPH_RECORDED_READBACK EMPTY"
publisher=$(spawn_publisher)
console_monitor=$(spawn_console)
await_pass
browser_stage PASS PASS
echo "MATHGRAPH_RECORDED_READBACK PASS"
# Remove and restore the file while the same publisher is running.
docker exec "$runner" mv "$token_file" "$token_file.disabled"
credential_withdrawn=0
for attempt in $(seq 1 8); do
  if read_effective CREDENTIAL_MISSING; then credential_withdrawn=1; break; fi
  sleep 2
done
test "$credential_withdrawn" = 1
browser_stage CREDENTIAL_WITHDRAWN UNKNOWN
echo "MATHGRAPH_CREDENTIAL_READBACK WITHDRAWN"
docker exec "$runner" mv "$token_file.disabled" "$token_file"
await_pass
browser_stage CREDENTIAL_RESTORED PASS
echo "MATHGRAPH_CREDENTIAL_READBACK RESTORED"
# Publisher stays active; a stopped display monitor must lose displayed authority.
cli script stop "$console_monitor"
sleep 10
read_effective PASS
browser_stage MONITOR_STOPPED UNKNOWN
console_monitor=$(spawn_console)
browser_stage MONITOR_RESTARTED PASS
cli script stop "$publisher"
# No replacement sample is injected: only the consumer's independent lease can expire.
sleep 35
read_effective STALE
browser_stage PUBLISHER_STOPPED UNKNOWN
echo "MATHGRAPH_RECORDED_READBACK STALE"
publisher=$(spawn_publisher)
await_pass
browser_stage PUBLISHER_RESTORED PASS
echo "MATHGRAPH_RECORDED_READBACK RESTORED"
wait "$browser_pid"
trap - EXIT
cat "$RUNNER_TEMP/mathgraph-recorded-browser.log"
cli script stop "$console_monitor"
cli script stop "$publisher"
docker exec "$runner" rm -f "$token_file"
rm -f "$fixture/pins.json"
echo "Installed recorded service/publisher/reader lifecycle: 4/4"
echo "Installed file credential withdrawal and restoration: 2/2"
