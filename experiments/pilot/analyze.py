"""汇总 pilot 运行结果：按 (mode, gamma) 聚合成功率、平均质量分、逐位贡献。

用法：python experiments/pilot/analyze.py [runs目录]
读取 runs/<mode>_g<gamma>.csv，输出 Markdown 表 + variance 提示，并写 matrix_summary.csv。
"""
from __future__ import annotations

import csv
import glob
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(runs_dir):
    episodes = {}   # (mode, gamma, task) -> {"C":..,"success":..,"c":[..],"reward":[..]}
    by_agent = {}   # (mode, gamma, agent) -> [c]
    for path in sorted(glob.glob(os.path.join(runs_dir, "*.csv"))):
        name = os.path.basename(path)
        m = re.match(r"^(base|po|fo)_g([\d.]+)\.csv$", name)
        if not m:
            continue
        mode, gamma = m.group(1), m.group(2)
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                key = (mode, gamma, row["task_id"])
                ep = episodes.setdefault(key, {"C": float(row["C"]), "success": int(row["success"]),
                                               "c": {}, "reward": {}})
                i = int(row["agent"])
                ep["c"][i] = float(row["c_i"])
                ep["reward"][i] = float(row["reward"])
                by_agent.setdefault((mode, gamma, i), []).append(float(row["c_i"]))
    return episodes, by_agent


def main():
    runs_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "runs")
    episodes, by_agent = load(runs_dir)
    if not episodes:
        print("没有可用的 runs/*.csv")
        return 1

    cells = sorted({(k[0], float(k[1])) for k in episodes},
                   key=lambda t: (["base", "po", "fo"].index(t[0]), t[1]))
    rows = []
    for mode, gamma in cells:
        keys = [k for k in episodes if k[0] == mode and float(k[1]) == gamma]
        succ = [episodes[k]["success"] for k in keys]
        Cs = [episodes[k]["C"] for k in keys]
        n_agents = max(max(episodes[k]["c"]) for k in keys)
        per_agent = []
        for i in range(1, n_agents + 1):
            vals = [episodes[k]["c"].get(i) for k in keys if episodes[k]["c"].get(i) is not None]
            per_agent.append(statistics.mean(vals) if vals else float("nan"))
        Rs = [statistics.mean(episodes[k]["reward"].values()) for k in keys]
        rows.append({
            "mode": mode, "gamma": gamma, "episodes": len(keys),
            "success_rate": statistics.mean(succ),
            "mean_C": statistics.mean(Cs),
            "sd_C": statistics.stdev(Cs) if len(Cs) > 1 else 0.0,
            "mean_c_agent": per_agent,
            "mean_R": statistics.mean(Rs),
        })

    hdr = ["mode", "gamma", "eps", "success", "meanC", "sdC"] + [f"c{i+1}" for i in range(3)] + ["meanR"]
    print("| " + " | ".join(hdr) + " |")
    print("|" + "|".join(["---"] * len(hdr)) + "|")
    for r in rows:
        cs = [f"{v:.2f}" for v in r["mean_c_agent"]]
        print(f"| {r['mode']} | {r['gamma']:g} | {r['episodes']} | {r['success_rate']:.0%} | "
              f"{r['mean_C']:.3f} | {r['sd_C']:.3f} | " + " | ".join(cs) +
              f" | {r['mean_R']:.2f} |")

    out = os.path.join(runs_dir, "matrix_summary.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for r in rows:
            w.writerow([r["mode"], r["gamma"], r["episodes"], f"{r['success_rate']:.4f}",
                        f"{r['mean_C']:.4f}", f"{r['sd_C']:.4f}",
                        *[f"{v:.4f}" for v in r["mean_c_agent"]], f"{r['mean_R']:.4f}"])
    print(f"\nwritten: {out}")

    # 快速读法提示
    print("\n读法：success=末位质量分达阈值的比例；c1..c3=第 1..3 位平均质量分；")
    print("base=无机制无历史（对照）；po=只看前一位；fo=看全部前驱。")
    if len(cells) > 1:
        base = next((r for r in rows if r["mode"] == "base"), None)
        if base:
            print(f"对照 base 成功率 {base['success_rate']:.0%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
