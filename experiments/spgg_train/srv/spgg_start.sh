#!/usr/bin/env bash
# 在 RunPod Pod 上跑 MAC-SPGG 训练期趋势复现（两臂：spgg / plain）
# 用法：bash /workspace/spgg_train/srv/spgg_start.sh [tag] [updates] [eps] [eval_n] [workers]
set -euo pipefail

TAG=${1:-v1}
UPDATES=${2:-12}
EPS=${3:-64}
EVAL_N=${4:-100}
WORKERS=${5:-24}

WS=${WS:-/workspace}
VENV=${VENV:-$WS/.venv-vllm}
MODEL_DIR=${MODEL_DIR:-$WS/models/llm/qwen25-15b-instruct}
REPO=${REPO:-Qwen/Qwen2.5-1.5B-Instruct}
PORT=${PORT:-8000}
API_KEY=${API_KEY:-change-me}
PKG=${PKG:-$WS/spgg_train}
OUT=${OUT:-$WS/spgg_runs}
LOGD=${LOGD:-$WS/logs}
PY="$VENV/bin/python"
PER_AGENT=${PER_AGENT:-1}          # 1 = per-agent actor-critic (closer to the paper)
ALLOW_DOWNLOAD=${ALLOW_DOWNLOAD:-0} # 1 = allow the 1.5B snapshot download (explicit opt-in)
EVAL_SEED=${EVAL_SEED:-20261222}
TRAIN_SEED=${TRAIN_SEED:-42}
# v7 机制实验开关（默认值 = v5/v6 行为：last 聚合、B=1、k=1、γ=1.5、λ=0.30、κ=1）
AGGREGATE=${AGGREGATE:-last}
THRESH_B=${THRESH_B:-1.0}
SAMPLES=${SAMPLES:-1}
GAMMA=${GAMMA:-1.5}
LAM=${LAM:-0.30}
KAPPA=${KAPPA:-1,1,1}
EVAL_EVERY=${EVAL_EVERY:-2}

mkdir -p "$OUT" "$LOGD" "$(dirname "$MODEL_DIR")"

echo "== [1/4] 模型（不自动 pip / 不自动下载，除非显式 opt-in） =="
if [ -f "$MODEL_DIR/config.json" ]; then
  echo "model present: $MODEL_DIR"
else
  if [ "$ALLOW_DOWNLOAD" != "1" ]; then
    echo "FATAL: no model at $MODEL_DIR and ALLOW_DOWNLOAD!=1; refusing to guess network cost." >&2
    echo "       put verified weights on the volume, or rerun with ALLOW_DOWNLOAD=1 to fetch $REPO (~3 GB)." >&2
    exit 5
  fi
  echo "download $REPO -> $MODEL_DIR (explicitly allowed)"
  "$PY" - <<PY
from huggingface_hub import snapshot_download
snapshot_download(repo_id="$REPO", local_dir="$MODEL_DIR",
                  allow_patterns=["*.json","*.safetensors","*.txt","*.model"])
print("ok")
PY
fi

echo "== [2/4] 启动 vLLM =="
if [ ! -x "$VENV/bin/vllm" ]; then
  echo "FATAL: $VENV/bin/vllm missing; this script never pip-installs (cost/time must be decided first)." >&2
  echo "       create the venv deliberately, then rerun preflight.sh before starting a paid run." >&2
  exit 5
fi
if curl -s -m 3 "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
  echo "vllm already up"
else
  export VLLM_USE_FLASHINFER_SAMPLER=0
  export TORCHINDUCTOR_CACHE_DIR=${TORCHINDUCTOR_CACHE_DIR:-$WS/cache/inductor}
  nohup "$VENV/bin/vllm" serve "$MODEL_DIR" \
    --served-model-name writer --api-key "$API_KEY" \
    --host 127.0.0.1 --port "$PORT" \
    --max-model-len 4096 --gpu-memory-utilization 0.85 \
    --max-num-seqs ${MAX_SEQS:-64} --enable-prefix-caching \
    > "$LOGD/vllm.log" 2>&1 &
  echo "vllm pid $!"
  for i in $(seq 1 480); do
    if curl -s -m 3 "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
      echo "vllm ready after ${i}s"; break
    fi
    sleep 1
    if [ "$i" = 480 ]; then echo "vllm failed to start after 480s"; tail -n 40 "$LOGD/vllm.log"; exit 1; fi
  done
fi
curl -s "http://127.0.0.1:$PORT/v1/models" -H "Authorization: Bearer $API_KEY" | head -c 400; echo

echo "== [3/4] 训练两臂 =="
cd "$WS"
for ARM in spgg plain; do
  echo "-- arm=$ARM"
  PA_FLAG=""
  if [ "$PER_AGENT" = "1" ]; then PA_FLAG="--per-agent-policy"; fi
  "$PY" -m spgg_train.train \
    --arm "$ARM" --backbone vllm --tag "$TAG" \
    --base-url "http://127.0.0.1:$PORT/v1" --api-key "$API_KEY" \
    --model writer --workers "$WORKERS" \
    --updates "$UPDATES" --episodes-per-update "$EPS" \
    --eval-n "$EVAL_N" --eval-every "$EVAL_EVERY" --protocol PO \
    --aggregate "$AGGREGATE" --B "$THRESH_B" --samples "$SAMPLES" \
    --gamma "$GAMMA" --lam "$LAM" --kappa "$KAPPA" \
    --eval-seed "$EVAL_SEED" --seed "$TRAIN_SEED" $PA_FLAG \
    --out "$OUT" 2>&1 | tee "$LOGD/train-$TAG-$ARM.log"
done

echo "== [4/4] 画图 + 打包 =="
if "$PY" -m spgg_train.plot --runs "$OUT" --tag "$TAG" --out "$OUT/figs"; then
  echo "plot ok"
else
  echo "!! plot failed (results below are still packaged)" >&2
fi
tar -czf "$WS/results-$TAG.tar.gz" -C "$WS" \
  "spgg_runs/$TAG-spgg" "spgg_runs/$TAG-plain" "spgg_runs/figs" "spgg_runs/eval_qids-$TAG.json" \
  "logs/train-$TAG-spgg.log" "logs/train-$TAG-plain.log" "logs/spgg-$TAG.log" 2>/dev/null || \
  tar -czf "$WS/results-$TAG.tar.gz" -C "$WS" spgg_runs logs
test -s "$WS/results-$TAG.tar.gz" || { echo "FATAL: artifact missing" >&2; exit 6; }
echo "artifact: $WS/results-$TAG.tar.gz"
