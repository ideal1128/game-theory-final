#!/usr/bin/env bash
# Run both arms for one tag against an already-warm vLLM on 127.0.0.1:8000.
# Per-tag log files (logs/train-$TAG-$ARM.log) so a reused pod never shows stale progress.
# usage: run_tag.sh TAG UPDATES EPS EVAL_N WORKERS
set -u
TAG=$1; UPDATES=$2; EPS=$3; EVALN=$4; WORKERS=$5; EVALEVERY=${6:-2}; PA=${7:-0}
WS=/workspace
PY="$WS/.venv-vllm/bin/python3"
LOGD="$WS/logs"
mkdir -p "$LOGD"
echo "== run_tag $TAG updates=$UPDATES eps=$EPS eval=$EVALN workers=$WORKERS $(date -u) =="
PA_FLAG=""; if [ "$PA" = "1" ]; then PA_FLAG="--per-agent-policy"; fi
for ARM in spgg plain; do
  echo "-- arm=$ARM"
  "$PY" -m spgg_train.train \
    --arm "$ARM" --backbone vllm --tag "$TAG" \
    --base-url http://127.0.0.1:8000/v1 --api-key change-me \
    --model writer --workers "$WORKERS" \
    --updates "$UPDATES" --episodes-per-update "$EPS" \
    --eval-n "$EVALN" --eval-every "$EVALEVERY" --protocol PO $PA_FLAG \
    --eval-seed 20261222 --seed 11 \
    --out "$WS/spgg_runs" 2>&1 | tee "$LOGD/train-$TAG-$ARM.log"
  echo "-- arm=$ARM done rc=${PIPESTATUS[0]}"
done
echo "== run_tag $TAG finished $(date -u) =="
