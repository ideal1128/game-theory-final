#!/usr/bin/env bash
# Score every final policy on the same 200 held-out items, dumping per-item raw rows
# so paired tests (McNemar / Newcombe) are possible.
set -u
cd /workspace
PY=.venv-vllm/bin/python3
run() {  # run dir -> out json
  echo "=== $1"
  $PY -m spgg_train.eval_policy --run "$1" --n 200 --eval-seed 777 \
    --base-url http://127.0.0.1:8000/v1 --api-key change-me --model writer --workers 12 \
    --gsm8k /tmp/gsm8k_test.jsonl --out "$2"
}
run spgg_runs/untrained      /workspace/spgg_runs/v5eval-untrained.json
run spgg_runs/v5bin-spgg     /workspace/spgg_runs/v5eval-spgg.json
run spgg_runs/v5bin-plain    /workspace/spgg_runs/v5eval-plain.json
run spgg_runs/v6pa-spgg      /workspace/spgg_runs/v6eval-spgg.json
run spgg_runs/v6pa-plain     /workspace/spgg_runs/v6eval-plain.json
echo "=== all done"
