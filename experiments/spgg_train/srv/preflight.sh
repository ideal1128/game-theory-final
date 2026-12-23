#!/usr/bin/env bash
# Read-only preflight for the MAC-SPGG training-period run. Creates nothing, installs nothing.
# Prints PASS/FAIL per check plus the call budget; exits 4 if any required item is missing.
# Usage: bash srv/preflight.sh
set -uo pipefail

WS=${WS:-/workspace}
VENV=${VENV:-$WS/.venv-vllm}
MODEL_DIR=${MODEL_DIR:-$WS/models/llm/qwen25-15b-instruct}
PORT=${PORT:-8000}
PKG=${PKG:-$WS/spgg_train}
OUT=${OUT:-$WS/spgg_runs}
# 预算算术必须用本次真实参数（$1..$3），否则日志里的数字和实际提交对不上。
UPDATES=${1:-${UPDATES:-12}}
EPS=${2:-${EPS:-64}}
EVAL_N=${3:-${EVAL_N:-100}}

FAILS=0
ok()   { echo "PASS  $*"; }
bad()  { echo "FAIL  $*"; FAILS=$((FAILS+1)); }
warn() { echo "WARN  $*"; }

echo "== preflight: host =="
if command -v nvidia-smi >/dev/null 2>&1; then
  ok "nvidia-smi present"
  nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader 2>&1 | sed 's/^/      /'
else
  bad "no nvidia-smi -> not a GPU pod"
fi

FREE_GB=$(df -BG "$WS" 2>/dev/null | awk 'NR==2{gsub("G","",$4); print $4}')
echo "      free on $WS: ${FREE_GB:-unknown} GB"
if [ -n "${FREE_GB:-}" ] && [ "$FREE_GB" -lt 20 ]; then warn "less than 20 GB free"; fi

echo "== preflight: verified venv (must already exist on the volume) =="
if [ -x "$VENV/bin/python" ]; then ok "venv python: $VENV/bin/python"; else bad "missing $VENV/bin/python"; fi
if [ -x "$VENV/bin/vllm" ]; then
  ok "vllm binary: $VENV/bin/vllm"
else
  bad "missing $VENV/bin/vllm (this script never pip-installs; install it deliberately, then re-run)"
fi
if [ -x "$VENV/bin/python" ]; then
  V=$("$VENV/bin/python" -c 'import vllm, torch; print(vllm.__version__, torch.__version__)' 2>&1) \
    && ok "versions: $V" || bad "import vllm/torch failed: $V"
  R=$("$VENV/bin/python" -c 'import requests; print(requests.__version__)' 2>&1) \
    && ok "requests: $R" || bad "import requests failed: $R"
fi

echo "== preflight: model weights on the volume =="
if [ -f "$MODEL_DIR/config.json" ] && ls "$MODEL_DIR"/*.safetensors >/dev/null 2>&1; then
  ok "model present: $MODEL_DIR"
  du -sh "$MODEL_DIR" 2>/dev/null | sed 's/^/      /'
else
  bad "no complete model at $MODEL_DIR (start script will not auto-download unless ALLOW_DOWNLOAD=1)"
fi

echo "== preflight: serving port =="
if curl -s -m 3 "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
  ok "vLLM already serving on :$PORT"
else
  warn "nothing on :$PORT (start script will launch it)"
fi

echo "== preflight: package + data path =="
[ -f "$PKG/train.py" ] && ok "package at $PKG" || bad "missing $PKG/train.py"
GSM_CACHE=${TMPDIR:-/tmp}/gsm8k_test.jsonl
if [ -f "$GSM_CACHE" ]; then ok "gsm8k cache: $GSM_CACHE"; else warn "gsm8k not cached; train.py downloads it (needs outbound https)"; fi
if curl -sI -m 8 https://raw.githubusercontent.com/ >/dev/null 2>&1; then ok "outbound https reachable"; else warn "no outbound https (gsm8k download would fail)"; fi
[ -d "$OUT" ] && ok "output dir exists: $OUT" || warn "output dir $OUT does not exist yet (start script creates it)"

echo "== preflight: budget arithmetic (no USD promise) =="
GEN=$((UPDATES * EPS * 3))
EVALS=$((((UPDATES / 2) + 2) * EVAL_N * 3))
echo "      train generations: $GEN ; eval generations: $EVALS ; total vLLM calls: $((GEN + EVALS))"
echo "      hours = total_calls * (sec/call at 3 concurrency) / workers; sec/call must be measured"
echo "      on this pod (first e2e smoke), not assumed. Pod list price: 0.89 USD/hr (SECURE 4090)."

echo
if [ "$FAILS" -gt 0 ]; then
  echo "PREFLIGHT_RESULT: FAIL ($FAILS check(s)) -> do not start a paid run until these are fixed"
  exit 4
fi
echo "PREFLIGHT_RESULT: OK"
