#!/usr/bin/env bash
# 新建 Pod 的容器内一次性引导（无网络卷时用）：建 venv + 装 vLLM + 拉模型。
# 只在 /workspace/.venv-vllm 缺失时运行；任何一步失败都非零退出，绝不进入付费训练。
# 用法：bash /workspace/spgg_train/srv/bootstrap.sh
# 设计：pip 有两次机会（默认索引 -> 清华镜像）且每次硬超时，避免小水管把美元烧在下载上。
set -euo pipefail
WS=${WS:-/workspace}
VENV=${VENV:-$WS/.venv-vllm}
MODEL_DIR=${MODEL_DIR:-$WS/models/llm/qwen25-15b-instruct}
REPO=${REPO:-Qwen/Qwen2.5-1.5B-Instruct}
# 0.10.2 的 torch 要求与镜像里的 2.8.0+cu128 对齐，避免 pip 再下另一份多 GB torch
VLLM_SPEC=${VLLM_SPEC:-vllm==0.10.2}
export HF_HOME=${HF_HOME:-$WS/models/hf_cache}
export TORCHINDUCTOR_CACHE_DIR=${TORCHINDUCTOR_CACHE_DIR:-$WS/cache/inductor}
PIP_CAP=${PIP_CAP:-600}
# 镜像已自带 torch 2.8.0+cu128：让 venv 复用系统 torch，pip 就只需下 vllm 与其小依赖
VENV_SYSTEM=${VENV_SYSTEM:-1}

mkdir -p "$VENV" "$(dirname "$MODEL_DIR")" "$HF_HOME"

if [ ! -x "$VENV/bin/python" ]; then
  SYS_FLAG=()
  if [ "$VENV_SYSTEM" = 1 ]; then SYS_FLAG=(--system-site-packages); fi
  python3 -m venv "${SYS_FLAG[@]}" "$VENV" || {
    python3 -m pip install --quiet virtualenv >/dev/null 2>&1 || true
    python3 -m virtualenv "${SYS_FLAG[@]}" "$VENV"
  }
fi
"$VENV/bin/python" -m pip install --upgrade pip >/dev/null

if "$VENV/bin/python" -c 'import vllm' 2>/dev/null; then
  echo "== vllm already importable, skip pip =="
  SKIP_PIP=1
else
  SKIP_PIP=0
fi

pip_try() {  # $1 = index url or "" ; returns 0 if vllm importable afterwards
  local idx="$1" idxarg=()
  if [ -n "$idx" ]; then idxarg=(--index-url "$idx"); fi
  echo "== pip: ${idx:-<default pypi>} (cap ${PIP_CAP}s) =="
  timeout "$PIP_CAP" "$VENV/bin/python" -m pip install "${idxarg[@]}" \
    --retries 20 --timeout 60 --resume-retries 30 "$VLLM_SPEC" 2>&1 | tail -n 15
  "$VENV/bin/python" -c 'import vllm' 2>/dev/null
}

indexes=()
if [ -n "${PIP_INDEX_URL:-}" ]; then
  indexes=("$PIP_INDEX_URL")
else
  indexes=("" "https://pypi.tuna.tsinghua.edu.cn/simple")
fi
ok=0
if [ "$SKIP_PIP" = 1 ]; then ok=1; fi
for idx in "${indexes[@]}"; do
  if [ "$ok" = 1 ]; then break; fi
  if pip_try "$idx"; then ok=1; break; fi
  echo "  attempt with '${idx:-default}' did not yield an importable vllm"
done

# venv 复用镜像自带 torch 时，venv 里新建的 nvidia/ 目录会遮蔽系统的 nvidia 子包
# （典型症状：ImportError: libcusparseLt.so.0）。把系统侧缺的链接补进来。
SYS_PURELIB=$(python3 -c 'import sysconfig;print(sysconfig.get_paths()["purelib"])')
V_NVIDIA="$VENV/lib/python3.12/site-packages/nvidia"
if [ -d "$SYS_PURELIB/nvidia" ]; then
  mkdir -p "$V_NVIDIA"
  for d in "$SYS_PURELIB"/nvidia/*; do
    b=$(basename "$d")
    [ -e "$V_NVIDIA/$b" ] || ln -s "$d" "$V_NVIDIA/$b"
  done
  echo "== nvidia libs linked from system torch =="
fi

# vLLM 0.10.2 与 transformers 5.x 不兼容：Qwen2Tokenizer 缺 all_special_tokens_extended，
# 症状是 vLLM 启动即 AttributeError。固定到 4.57.1。
timeout 300 "$VENV/bin/python" -m pip install --no-deps "transformers==4.57.1" \
  "tokenizers==0.22.2" "huggingface-hub==0.36.2" 2>&1 | tail -n 3 || true
if [ "$ok" != 1 ]; then
  echo "ERROR: could not install vllm from any index (network); refusing to start a paid run." >&2
  exit 2
fi
"$VENV/bin/python" - <<'PY'
import vllm, torch
print("vllm", vllm.__version__, "torch", torch.__version__, "cuda", torch.version.cuda)
PY

if [ ! -f "$MODEL_DIR/config.json" ]; then
  export HF_ENDPOINT=${HF_ENDPOINT:-https://huggingface.co}
  echo "== model download (HF_ENDPOINT=$HF_ENDPOINT) =="
  "$VENV/bin/python" - <<PY
from huggingface_hub import snapshot_download
snapshot_download(repo_id="$REPO", local_dir="$MODEL_DIR",
                  allow_patterns=["*.json","*.safetensors","*.txt","*.model"])
print("model ok")
PY
fi
echo "bootstrap ok"
