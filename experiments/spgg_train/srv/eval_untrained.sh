#!/usr/bin/env bash
# Score an untrained MetaPolicy on the same 200 held-out qids as the two arms.
set -eu
cd /workspace
PY=.venv-vllm/bin/python3
mkdir -p spgg_runs/untrained
$PY -c "import torch; from spgg_train.policy import MetaPolicy; torch.manual_seed(11); torch.save(MetaPolicy().state_dict(), 'spgg_runs/untrained/policy-0.pt')"
printf '%s\n' '{"arm": "spgg", "tag": "untrained"}' > spgg_runs/untrained/meta.json
$PY -m spgg_train.eval_policy \
  --run spgg_runs/untrained --n 200 --eval-seed 777 \
  --base-url http://127.0.0.1:8000/v1 --api-key change-me --model writer --workers 6 \
  --gsm8k /tmp/gsm8k_test.jsonl --out /workspace/spgg_runs/v5eval-untrained.json
