#!/usr/bin/env python
"""v7 配对分析：末位正确率（原口径）、mean C（机制口径）、quorum、逐位置/成本。

只读 runs/<tag>-spgg/raw.jsonl 与 runs/<tag>-plain/raw.jsonl；
不读 log.jsonl 的汇总量，避免"聚合口径不透明"。
用法：python analyze_v7.py --tag v7 [--phase final]
"""
from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

N_AGENTS = 3


def read_rows(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def per_item(rows: list[dict], phase: str) -> dict[str, dict]:
    """每个 qid 取所选 phase 的最后一轮记录（k 采样已聚合到 c_val）。"""
    items: dict[str, dict] = {}
    for r in rows:
        if r.get("phase") != phase:
            continue
        qid = r.get("qid")
        agent = int(r.get("agent", -1))
        cur = items.setdefault(qid, {"C": r.get("C", 0.0), "last": False,
                                     "c": [0.0] * N_AGENTS, "tok": [0.0] * N_AGENTS,
                                     "sample_preds": []})
        cur["C"] = float(r.get("C", 0.0))
        cur["c"][agent] = float(r.get("c_val", 0.0))
        cur["tok"][agent] = float(r.get("tokens", 0.0))
        if agent == N_AGENTS - 1:
            cur["last"] = bool(float(r.get("correct", 0.0)) >= 0.5)
    return items


def binom_two_sided(b01: int, b10: int) -> float:
    n = b01 + b10
    if n == 0:
        return 1.0
    k = min(b01, b10)
    p = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n) * 2
    return min(1.0, p)


def boot_ci(values: list[float], reps: int = 5000, seed: int = 7) -> tuple[float, float, float]:
    if not values:
        return 0.0, 0.0, 0.0
    mean = sum(values) / len(values)
    rng = random.Random(seed)
    means = []
    for _ in range(reps):
        means.append(sum(values[rng.randrange(len(values))] for _ in range(len(values))) / len(values))
    means.sort()
    return mean, means[int(0.025 * reps)], means[int(0.975 * reps) - 1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v7")
    ap.add_argument("--phase", default="final_oos",
                    help="raw.jsonl phase to compare (train.py writes baseline/eval/final_oos)")
    ap.add_argument("--runs", default="runs")
    args = ap.parse_args()

    root = Path(args.runs)
    arms = {}
    for arm in ("spgg", "plain"):
        rows = read_rows(root / f"{args.tag}-{arm}" / "raw.jsonl")
        phases = sorted({r.get("phase") for r in rows})
        target = args.phase if args.phase in phases else phases[-1]
        arms[arm] = (per_item(rows, target), target, phases)
    spgg, phase_used, phases_s = arms["spgg"]
    plain, _, phases_p = arms["plain"]
    qids = sorted(set(spgg) & set(plain))
    print(f"tag={args.tag} phase={phase_used} (spgg phases={phases_s}, plain phases={phases_p})")
    print(f"paired qids: {len(qids)} (spgg {len(spgg)}, plain {len(plain)})")
    if not qids:
        return 1

    # 1) 末位正确率（原口径）
    d_last = [int(spgg[q]["last"]) - int(plain[q]["last"]) for q in qids]
    s_last = sum(1 for q in qids if spgg[q]["last"])
    p_last = sum(1 for q in qids if plain[q]["last"])
    b01 = sum(1 for q in qids if spgg[q]["last"] and not plain[q]["last"])
    b10 = sum(1 for q in qids if plain[q]["last"] and not spgg[q]["last"])
    print("\n[1] last-position accuracy (original definition)")
    print(f"  spgg={s_last}/{len(qids)}={s_last/len(qids):.4f}  plain={p_last}/{len(qids)}={p_last/len(qids):.4f}")
    print(f"  diff={(s_last-p_last)/len(qids)*100:+.2f}pp  b01={b01} b10={b10}  McNemar exact p={binom_two_sided(b01,b10):.4f}")

    # 2) mean C（机制口径，连续）
    d_c = [spgg[q]["C"] - plain[q]["C"] for q in qids]
    mean_d, lo, hi = boot_ci(d_c)
    print("\n[2] mean C (per-item C averaged; primary mechanism metric)")
    print(f"  spgg={sum(spgg[q]['C'] for q in qids)/len(qids):.4f}  plain={sum(plain[q]['C'] for q in qids)/len(qids):.4f}")
    print(f"  paired diff={mean_d:+.4f} bootstrap95%=[{lo:+.4f},{hi:+.4f}]  win/loss/tie="
          f"{sum(1 for d in d_c if d>1e-9)}/{sum(1 for d in d_c if d<-1e-9)}/{sum(1 for d in d_c if abs(d)<=1e-9)}")

    # 3) quorum (C>=B) 配对
    B = 0.6
    q_spgg = [1 if spgg[q]["C"] >= B - 1e-9 else 0 for q in qids]
    q_plain = [1 if plain[q]["C"] >= B - 1e-9 else 0 for q in qids]
    q01 = sum(1 for a, b in zip(q_spgg, q_plain) if a and not b)
    q10 = sum(1 for a, b in zip(q_spgg, q_plain) if b and not a)
    dq = [a - b for a, b in zip(q_spgg, q_plain)]
    mq, lq, hq = boot_ci(dq)
    print(f"\n[3] quorum (C>={B})")
    print(f"  spgg={sum(q_spgg)}/{len(qids)}={sum(q_spgg)/len(qids):.4f}  plain={sum(q_plain)}/{len(qids)}={sum(q_plain)/len(qids):.4f}")
    print(f"  diff={mq:+.4f} bootstrap95%=[{lq:+.4f},{hq:+.4f}]  b01={q01} b10={q10}  p={binom_two_sided(q01,q10):.4f}")

    # 4) 逐位置 c 与成本
    print("\n[4] per-agent c / tokens")
    for arm, items in (("spgg", spgg), ("plain", plain)):
        c = [sum(items[q]["c"][i] for q in qids) / len(qids) for i in range(N_AGENTS)]
        t = [sum(items[q]["tok"][i] for q in qids) / len(qids) for i in range(N_AGENTS)]
        print(f"  {arm:5s} c={['%.3f' % x for x in c]}  tokens={['%.1f' % x for x in t]}")

    # 5) 两臂预测分歧率（末位）
    dis = sum(1 for q in qids if spgg[q]["last"] != plain[q]["last"])
    print(f"\n[5] last-answer disagreement: {dis}/{len(qids)}={dis/len(qids):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
