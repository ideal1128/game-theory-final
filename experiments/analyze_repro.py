# -*- coding: utf-8 -*-
"""按条件、按位置统计 GSM8K 复现结果：每人答案正确率、一致率、token 分布。

用法：
    python experiments/analyze_repro.py                # 默认 repro_*.csv（60 题与预算对照、弱基座）
    python experiments/analyze_repro.py repro200_       # 200 题扩样
"""
import csv, glob, os, re, sys, collections

pattern = sys.argv[1] if len(sys.argv) > 1 else "repro_"
runs = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "runs", pattern + "*.csv")))
if not runs:
    sys.exit("no csv for pattern: " + pattern)

print(f"{'cond':24s} {'n':>3s} {'final':>6s} {'any':>6s} {'agree':>6s} {'tok/task':>9s}  per-position ok")
for f in runs:
    rows = list(csv.DictReader(open(f, encoding="utf-8")))
    if not rows:
        continue
    by_q = collections.defaultdict(list)
    for r in rows:
        by_q[r["qid"]].append(r)
    npos = max(int(r["i"]) for r in rows)
    pos_ok = collections.Counter()
    pos_tot = collections.Counter()
    final = any_ = agree = 0
    tok_q = 0
    for q, rs in by_q.items():
        rs.sort(key=lambda r: int(r["i"]))
        fin = rs[-1]["ok"] == "1"
        final += fin
        any_ += any(r["ok"] == "1" for r in rs)
        preds = [r["pred"] for r in rs]
        agree += len(set(preds)) == 1
        for r in rs:
            i = int(r["i"]); pos_tot[i] += 1
            pos_ok[i] += r["ok"] == "1"
            tok_q += int(r["tokens"])
    qn = len(by_q)
    per = " ".join(f"{pos_ok[i]/max(1,pos_tot[i])*100:5.1f}" for i in range(1, npos + 1))
    base = os.path.basename(f)
    base = re.sub(r"_\d{8}_\d{6}\.csv$", "", base)
    label = base[len(pattern):] if base.startswith(pattern) else base
    print(f"{label:24s} {npos:3d} {final/qn*100:5.1f}% {any_/qn*100:5.1f}% "
          f"{agree/qn*100:5.1f}% {tok_q/max(1,qn):9.0f}  {per}")
