"""MAC-SPGG 推理期 pilot —— 编排与 CLI（零训练）。

用法（在项目根 game-theory-final 下）：
  python experiments/pilot/run.py --client mock --mode po --gamma 2.0
  python experiments/pilot/run.py --client mock --compare --gamma 0.5
  MACSPGG_BASE_URL=... MACSPGG_API_KEY=... MACSPGG_MODEL=... \
      python experiments/pilot/run.py --client openai --mode fo --gamma 2.0

注意：mock 只验证"提示词-编排-打分-奖励-CSV"这条管线，不能用来证明机制有效；
机制有效性必须用真实 LLM 跑（见 README）。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from core import (CMIN, CMAX, TASK_SETS, build_prompt, client_from_env,  # noqa: E402
                  dist_view, reward, score_agent, to_quality)

FIELDS = ["mode", "task_id", "agent", "c_i", "C", "success", "reward"]
SUMMARY_FIELDS = ["mode", "episodes", "success_rate", "mean_c", "mean_C", "mean_reward", "mean_tokens"]


def run_once(client, cfg, mode: str, tasks, repeat: int = 1) -> list[dict]:
    rows = []
    for r in range(repeat):
        for t in tasks:
            tid = t["id"] if repeat == 1 else f"{t['id']}#{r + 1}"
            history, cs = [], []
            n = int(cfg["n"])
            for i in range(1, n + 1):
                prompt = build_prompt(t, history, mode, i, n, cfg)
                try:
                    answer = client.generate(prompt, t)
                except Exception as exc:  # 真实 API 失败不应中断整批
                    answer = ""
                    print(f"[warn] {tid} agent {i} 调用失败: {exc}", file=sys.stderr)
                c = to_quality(score_agent(answer, t, i, n), cfg["cmin"], cfg["cmax"])
                cs.append(c)
                history.append(answer)
                rows.append({"mode": mode, "task_id": tid, "agent": i,
                             "c_i": round(c, 4), "C": None, "success": None, "reward": None})
            C = cs[-1]
            success = int(C >= cfg["B"])
            for i, c in enumerate(cs, 1):
                rows[-len(cs) + i - 1]["C"] = round(C, 4)
                rows[-len(cs) + i - 1]["success"] = success
                rows[-len(cs) + i - 1]["reward"] = round(
                    reward(c, C, cfg["B"], cfg["kappa"][i - 1], cfg), 4)
    return rows


def summarize(rows, mode: str) -> dict:
    n = len(rows)
    if not n:
        return {}
    return {
        "mode": mode,
        "episodes": len({(r["task_id"]) for r in rows}),
        "success_rate": round(sum(r["success"] for r in rows) / n, 4),
        "mean_c": round(sum(r["c_i"] for r in rows) / n, 4),
        "mean_C": round(sum(r["C"] for r in rows) / n, 4),
        "mean_reward": round(sum(r["reward"] for r in rows) / n, 4),
        "mean_tokens": "",
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="MAC-SPGG inference-time pilot")
    ap.add_argument("--client", choices=["mock", "openai"], default="mock")
    ap.add_argument("--mode", choices=["po", "fo", "base"], default="po")
    ap.add_argument("--compare", action="store_true", help="同一配置下跑 PO / FO / base 各一遍")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--gamma", type=float, default=2.0)
    ap.add_argument("--rho-n", type=float, default=1.5)
    ap.add_argument("--penalty", type=float, default=10.0)
    ap.add_argument("--B", type=float, default=0.8)
    ap.add_argument("--kappa", default="0.6,1.0,1.4")
    ap.add_argument("--cmin", type=float, default=CMIN)
    ap.add_argument("--cmax", type=float, default=CMAX)
    ap.add_argument("--task-set", choices=list(TASK_SETS), default="hard",
                    help="easy=单跳算术（易 ceiling）；hard=多步推理+博弈论常识")
    ap.add_argument("--limit", type=int, default=0, help="只跑前 N 个任务（0=全部）")
    ap.add_argument("--repeat", type=int, default=1, help="每个任务重复几遍（增大样本）")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--mock-effort", type=float, default=0.6)
    ap.add_argument("--max-tokens", type=int, default=300, help="单次回答上限；thinking 开启时要调大")
    ap.add_argument("--thinking", choices=["disabled", "enabled", "auto"], default="disabled",
                    help="推理型模型的 thinking 开关；auto=不传字段（服务端默认，通常开启）")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)

    kappa = [float(x) for x in args.kappa.split(",")]
    if len(kappa) < args.n:
        kappa = (kappa * args.n)[:args.n]
    cfg = {"n": args.n, "gamma": args.gamma, "rho_n": args.rho_n, "penalty": args.penalty,
           "B": args.B, "kappa": kappa, "cmin": args.cmin, "cmax": args.cmax,
           "mock_effort": args.mock_effort, "temperature": 0.7, "thinking": args.thinking,
           "max_tokens": args.max_tokens}

    tasks = TASK_SETS[args.task_set]
    tasks = tasks[: args.limit] if args.limit else tasks
    if args.task_set == "dist":
        tasks = [dist_view(t, args.n) for t in tasks]
    modes = ["po", "fo", "base"] if args.compare else [args.mode]
    out = args.out or os.path.join(HERE, "runs", f"{args.client}_{args.task_set}_g{args.gamma:g}.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)

    all_rows, summaries = [], []
    for mode in modes:
        client = client_from_env(args.client, cfg, seed=args.seed)
        t0 = time.time()
        rows = run_once(client, cfg, mode, tasks, repeat=args.repeat)
        all_rows.extend(rows)
        s = summarize(rows, mode)
        s["wall_s"] = round(time.time() - t0, 1)
        summaries.append(s)
        print(f"[{mode}] tasks={len(tasks)}x{args.repeat} n={args.n} gamma={args.gamma} "
              f"success={s['success_rate']:.2%} mean_c={s['mean_c']:.3f} "
              f"mean_R={s['mean_reward']:.3f} ({s['wall_s']}s)", flush=True)

    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(all_rows)
    print(f"CSV -> {out}")
    print(json.dumps(summaries, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
