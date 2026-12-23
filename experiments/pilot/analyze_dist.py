"""汇总 dist 任务集的矩阵结果：按 (mode, gamma) 聚合，输出 Markdown 表 + CSV。

用法（项目根）：
    python experiments/pilot/analyze_dist.py
读取 experiments/pilot/runs/dist_*.csv，写 runs/dist_summary.md 与 runs/dist_summary.csv。
"""
from __future__ import annotations

import csv
import glob
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "runs")


def load():
    groups = defaultdict(lambda: {"eps": set(), "rows": []})
    for path in sorted(glob.glob(os.path.join(RUNS, "dist_*.csv"))):
        m = re.match(r"dist_(po|fo|base)_g([\d.]+)\.csv", os.path.basename(path))
        if not m:
            continue
        key = (m.group(1), float(m.group(2)))
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                groups[key]["rows"].append(r)
                groups[key]["eps"].add(r["task_id"])
    return groups


def summarize(key, data):
    rows = data["rows"]
    n = len(rows)
    if not n:
        return None
    by_agent = defaultdict(list)
    for r in rows:
        by_agent[int(r["agent"])].append(float(r["c_i"]))
    succ = sum(int(r["success"]) for r in rows) / n
    return {
        "mode": key[0], "gamma": key[1], "episodes": len(data["eps"]),
        "success_rate": round(succ, 4),
        "mean_c": round(sum(float(r["c_i"]) for r in rows) / n, 4),
        "c1": round(sum(by_agent[1]) / len(by_agent[1]), 4) if by_agent[1] else "",
        "c2": round(sum(by_agent[2]) / len(by_agent[2]), 4) if by_agent[2] else "",
        "c3": round(sum(by_agent[3]) / len(by_agent[3]), 4) if by_agent[3] else "",
        "mean_reward": round(sum(float(r["reward"]) for r in rows) / n, 4),
    }


def main():
    groups = load()
    out = [summarize(k, v) for k, v in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][0]))]
    out = [o for o in out if o]
    if not out:
        print("没有 dist_*.csv，先跑 run.py --task-set dist")
        return 1
    csv_path = os.path.join(RUNS, "dist_summary.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

    lines = ["| mode | γ | episodes | 成功率 | mean c | c1 | c2 | c3 | mean R |",
             "|---|---|---|---|---|---|---|---|---|"]
    for o in out:
        lines.append(f"| {o['mode']} | {o['gamma']:g} | {o['episodes']} | "
                     f"{o['success_rate']:.0%} | {o['mean_c']:.3f} | {o['c1']} | {o['c2']} | {o['c3']} | "
                     f"{o['mean_reward']:.3f} |")
    md = "\n".join(lines)
    with open(os.path.join(RUNS, "dist_summary.md"), "w", encoding="utf-8") as f:
        f.write(md + "\n")
    print(md)
    print(f"\nCSV -> {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
