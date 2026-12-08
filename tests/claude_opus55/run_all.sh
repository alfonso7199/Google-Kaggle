#!/usr/bin/env bash
# Runs the Claude Opus 5.5 Stage-2 scenarios locally: fake model + LiteLLM 1.90.
#   PLE_KIT=<google-research/ple checkout> PLE_DEV_TASKS=<dev set tasks/> \
#     tests/claude_opus55/run_all.sh <out_file> [scenario ...]
# Needs two Python environments (see README.md): $PROXY_VENV with
# litellm[proxy,google]==1.90.0 and $HARNESS_PY with requirements.txt.
set -u
OUT="${1:?out file}"
shift
SCENARIOS="${*:-baseline edits faults refusal nasty_mcp big_image direct anthropic_route storm empty_drop rejections cancel}"
T="$(cd "$(dirname "$0")" && pwd)"
HARNESS_DIR="${HARNESS_DIR:-$(cd "$T/../.." && pwd)}"
KIT="${PLE_KIT:?set PLE_KIT to a google-research/ple checkout}/kit/model_proxy"
W="${WORKDIR:-/tmp/claude-opus55}"
PROXY_VENV="${PROXY_VENV:-$W/proxy-venv}"
HARNESS_PY="${HARNESS_PY:-$W/harness-venv/bin/python}"
FAKE_PORT="${FAKE_PORT:-8799}"
PROXY_PORT="${PROXY_PORT:-4011}"
CFG=$W/proxycfg-$PROXY_PORT
mkdir -p "$CFG" "$W/logs"
cp "$T/vertex_fake_auth.py" "$KIT/effort_default.py" "$KIT/judge_fallback.py" "$CFG/"
sed "s/127.0.0.1:8799/127.0.0.1:$FAKE_PORT/g" "$T/litellm_test.yaml" > "$CFG/litellm_test.yaml"
export FAKE_URL="http://127.0.0.1:$FAKE_PORT" PROXY_URL="http://127.0.0.1:$PROXY_PORT"

pkill -f "fake_opus55.py $FAKE_PORT" 2>/dev/null; pkill -f "litellm --config $CFG" 2>/dev/null; sleep 1
"$HARNESS_PY" "$T/fake_opus55.py" "$FAKE_PORT" > "$W/fake-$FAKE_PORT.log" 2>&1 &
FAKE_PID=$!
( cd "$CFG" && exec "$PROXY_VENV/bin/litellm" --config "$CFG/litellm_test.yaml" --host 127.0.0.1 --port "$PROXY_PORT" ) > "$W/proxy-$PROXY_PORT.log" 2>&1 &
PROXY_PID=$!
for i in $(seq 1 90); do
  curl -s -m 2 -o /dev/null "$PROXY_URL/health/liveliness" && break
  sleep 1
done
curl -s -m 2 -o /dev/null "$PROXY_URL/health/liveliness" || { echo "proxy did not start"; tail -30 "$W/proxy-$PROXY_PORT.log"; kill $FAKE_PID $PROXY_PID; exit 2; }

: > "$OUT"
FAILS=0
for s in $SCENARIOS; do
  echo "=== $s" >&2
  HARNESS_DIR="$HARNESS_DIR" LOG_DIR="$W/logs-$PROXY_PORT" timeout 1700 "$HARNESS_PY" "$T/run_scenario.py" "$s" > "$W/scenario_${PROXY_PORT}_$s.out" 2>&1
  rc=$?
  line=$(grep '^RESULT ' "$W/scenario_${PROXY_PORT}_$s.out" | tail -1)
  [ -n "$line" ] || line="RESULT {\"scenario\": \"$s\", \"ok\": false, \"crash\": true}"
  echo "$line" >> "$OUT"
  [ $rc -eq 0 ] || FAILS=$((FAILS+1))
done
kill $FAKE_PID $PROXY_PID 2>/dev/null
echo "failed scenarios: $FAILS" >> "$OUT"
[ $FAILS -eq 0 ]
