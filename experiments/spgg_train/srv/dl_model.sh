#!/usr/bin/env bash
set -u
export HF_HOME=/workspace/models/hf_cache
mkdir -p /workspace/models/llm
V=/workspace/.venv-vllm/bin/python
echo "start $(date -u +%FT%TZ)"
"$V" - <<'PY'
import os
from huggingface_hub import snapshot_download
try:
    p = snapshot_download(repo_id="Qwen/Qwen2.5-1.5B-Instruct",
                          local_dir="/workspace/models/llm/qwen25-15b-instruct")
    print("DOWNLOADED", p)
except Exception as e:
    print("DOWNLOAD_FAILED", type(e).__name__, str(e)[:400])
    raise
PY
echo "DL_EXIT=$?"
ls -l /workspace/models/llm/qwen25-15b-instruct 2>/dev/null | head -20
du -sh /workspace/models/llm/qwen25-15b-instruct 2>/dev/null