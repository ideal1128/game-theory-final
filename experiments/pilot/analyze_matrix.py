"""汇总所有消融矩阵：exp_<tag>_<mode>_g<gamma>.csv -> runs/matrix_all.{csv,md}

tag 形如 flash_n3_p10 / flash_n5_p10 / flash_n3_p0 / pro_n3_p10，从中解析模型、n、罚金 P。
用法（项目根）： python experiments/pilot/analyze_matrix.py
"""
from __future__ import annotations

import csv
import glob
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "runs")
PAT = re.compile(r"exp_([a-z]+)_n(\d+)_p(\d+)_(po|fo|base)_g([\d.]+)\.csv$")


def main():
    groups = defaultdict(lambda: {"eps": set(), "rows": []})
    for path in sorted(glob.glob(os.path.join(RUNS, "exp_*.csv"))):
        m = PAT.search(os.path.basename(path))
        if not m:
            continue
        model, n, pen, mode, gamma = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4), float(m.group(5))
        key = (model, n, pen, mode, gamma)
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                groups[key]["rows"].append(r)
                groups[key]["eps"].add(r["task_id"])

    out = []
    maxn = 0
    for key, data in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], kv[0][4], kv[0][3])):
        rows = data["rows"]
        n_rows = len(rows)
        if not n_rows:
            continue
        by_agent = defaultdict(list)
        for r in rows:
            by_agent[int(r["agent"])].append(float(r["c_i"]))
        maxn = max(maxn, max(by_agent))
        rec = {"model": key[0], "n": key[1], "P": key[2], "mode": key[3], "gamma": key[4],
               "episodes": len(data["eps"]),
               "success_rate": round(sum(int(r["success"]) for r in rows) / n_rows, 4),
               "mean_c": round(sum(float(r["c_i"]) for r in rows) / n_rows, 4),
               "mean_reward": round(sum(float(r["reward"]) for r in rows) / n_rows, 4)}
        for i in range(1, 6):
            vals = by_agent.get(i, [])
            rec[f"c{i}"] = round(sum(vals) / len(vals), 4) if vals else ""
        out.append(rec)

    if not out:
        print("没有 exp_*.csv")
        return 1
    fields = ["model", "n", "P", "mode", "gamma", "episodes", "success_rate", "mean_c"] + \
             [f"c{i}" for i in range(1, maxn + 1)] + ["mean_reward"]
    with open(os.path.join(RUNS, "matrix_all.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)

    lines = ["| model | n | P | mode | γ | eps | 成功率 | mean c | mean R |",
             "|---|---|---|---|---|---|---|---|---|"]
    for o in out:
        lines.append(f"| {o['model']} | {o['n']} | {o['P']} | {o['mode']} | {o['gamma']:g} | "
                     f"{o['episodes']} | {o['success_rate']:.0%} | {o['mean_c']:.3f} | {o['mean_reward']:.3f} |")
    md = "\n".join(lines)
    with open(os.path.join(RUNS, "matrix_all.md"), "w", encoding="utf-8") as f:
        f.write(md + "\n")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
