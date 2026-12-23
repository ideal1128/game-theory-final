#!/usr/bin/env bash
# Run the two arms against an ALREADY healthy vLLM (recovery path when spgg_start.sh's
# health window was too short). Same env/flags as spgg_start.sh step [3/4].
set -uo pipefail
TAG=${1:-smoke1}; UPDATES=${2:-1}; EPS=${3:-2}; EVAL_N=${4:-3}; WORKERS=${5:-24}
WS=${WS:-/workspace}
VENV=${VENV:-$WS/.venv-vllm}
OUT=${OUT:-$WS/spgg_runs}
LOGD=${LOGD:-$WS/logs}
PORT=${PORT:-8000}
API_KEY=${API_KEY:-change-me}
PY="$VENV/bin/python"
PER_AGENT=${PER_AGENT:-1}
mkdir -p "$OUT" "$LOGD"
cd "$WS"
for ARM in spgg plain; do
  echo "-- arm=$ARM $(date -u +%FT%TZ)"
  PA_FLAG=""
  if [ "$PER_AGENT" = "1" ]; then PA_FLAG="--per-agent-policy"; fi
  "$PY" -m spgg_train.train \
    --arm "$ARM" --backbone vllm --tag "$TAG" \
    --base-url "http://127.0.0.1:$PORT/v1" --api-key "$API_KEY" \
    --model writer --workers "$WORKERS" \
    --updates "$UPDATES" --episodes-per-update "$EPS" \
    --eval-n "$EVAL_N" --eval-every 2 --protocol PO \
    --eval-seed 20261222 --seed 42 $PA_FLAG \
    --out "$OUT" 2>&1 | tee "$LOGD/train-$ARM.log"
done
echo "== plot =="
"$PY" -m spgg_train.plot --runs "$OUT" --tag "$TAG" --out "$OUT/figs" && echo "plot ok" || echo "plot failed"
tar -czf "$WS/results-$TAG.tar.gz" -C "$WS" "spgg_runs/$TAG-spgg" "spgg_runs/$TAG-plain" "spgg_runs/figs" "spgg_runs/eval_qids-$TAG.json" "logs/train-spgg.log" "logs/train-plain.log" "logs/spgg-run.log"
test -s "$WS/results-$TAG.tar.gz" && echo "artifact: $WS/results-$TAG.tar.gz" || echo "FATAL: artifact missing"