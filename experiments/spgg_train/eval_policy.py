"""Eval-only: load a trained meta-policy and score it on a fresh, larger eval set.

Why this exists: the main run evaluates 40 items per checkpoint, which is ~7pp standard
error. Two arms 5-10pp apart cannot be separated with that. This script re-scores the
FINAL policy of each arm on the same 200 held-out questions (same seed for both arms),
which is the cheapest way to give the comparison real power.

usage:
  python -m spgg_train.eval_policy --run spgg_runs/v5bin-spgg --n 200 --eval-seed 777 \
      --base-url http://127.0.0.1:8000/v1 --api-key change-me --out spgg_runs/v5eval-spgg.json
"""
import argparse
import json
import os

import torch

from .config import GameConfig, TrainConfig
from .policy import MetaPolicy
from .rollout import Rollout
from .train import build_pools, make_backbone, pick_eval_set, evaluate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="run dir holding policy-*.pt")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--eval-seed", type=int, default=777)
    ap.add_argument("--backbone", choices=["synthetic", "vllm"], default="vllm")
    ap.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    ap.add_argument("--api-key", default="change-me")
    ap.add_argument("--model", default="writer")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--protocol", choices=["PO", "FO"], default="PO")
    ap.add_argument("--per-agent-policy", action="store_true")
    ap.add_argument("--limit", type=int, default=1319)
    ap.add_argument("--gsm8k", default=None)
    ap.add_argument("--gsm8k-cache", default=None)
    # build_pools() reads args.eval_n; keep the two in sync so the eval pool is the
    # same size the training run used (both then reuse the same fixed qid file).
    ap.add_argument("--eval-n", type=int, default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.eval_n is None:
        args.eval_n = args.n      # build_pools sizes its held-out pool from eval_n

    src_meta = {}
    meta_path = os.path.join(args.run, "meta.json")
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            src_meta = json.load(f)

    # The arm does not change game parameters; only which reward the rollout stamps on
    # the steps. Metrics here are accuracy-based, so arm only affects the logged reward.
    tcfg = TrainConfig(arm=src_meta.get("arm", "spgg"), updates=0,
                       episodes_per_update=1, eval_n=args.n, eval_every=1)
    game = GameConfig()
    bb = make_backbone(args)
    _bb, train_pool, eval_pool = build_pools(args)
    # fresh, larger eval set: same seed for both arms, disjoint from the training pool
    eval_items, eval_meta = pick_eval_set(eval_pool, args.n, args.eval_seed,
                                          os.path.join(os.path.dirname(args.out),
                                                       "eval_qids-v5eval.json"))
    files = sorted(f for f in os.listdir(args.run) if f.startswith("policy-") and f.endswith(".pt"))
    policies = []
    for f in files:
        pol = MetaPolicy()
        pol.load_state_dict(torch.load(os.path.join(args.run, f), map_location="cpu"))
        pol.eval()
        policies.append(pol)
    policy = policies if (args.per_agent_policy or len(policies) > 1) else policies[0]

    ro = Rollout(bb, game, tcfg, protocol=args.protocol)
    ev, rows = evaluate(ro, policy, eval_items)
    # Dump per-item results so paired tests (McNemar / Newcombe) can be computed later;
    # aggregate metrics alone cannot support a paired claim.
    raw_path = args.out + ".raw.jsonl"
    with open(raw_path, "w", encoding="utf-8") as f:
        for k, it in enumerate(eval_items):
            steps = rows[k]
            f.write(json.dumps({
                "qid": it["qid"],
                "gold": it.get("gold"),
                "last_correct": steps[-1]["correct"],
                "agent_correct": [s["correct"] for s in steps],
                "tokens": [s["tokens"] for s in steps],
                "params": [s["params"] for s in steps],
                "answer_text": steps[-1].get("text", "")[-200:],
            }, ensure_ascii=False) + "\n")
    report = {
        "run": args.run,
        "raw": raw_path,
        "source_meta": src_meta,
        "eval_n": args.n,
        "eval_seed": args.eval_seed,
        "eval_qids_sha": eval_meta.get("qids") and __import__("hashlib").sha256(
            json.dumps(eval_meta["qids"]).encode()).hexdigest()[:12],
        "protocol": args.protocol,
        "game": {"B": game.B, "gamma": game.gamma, "rho": game.rho, "P": game.P, "lam": game.lam},
        "metrics": ev,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report["metrics"], ensure_ascii=False))


if __name__ == "__main__":
    main()
