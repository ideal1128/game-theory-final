# -*- coding: utf-8 -*-
"""200 题扩样的配对统计（末位 i=3，同 qid 配对）。

输出：
  - b01 = noSPGG 错 / SPGG 对；b10 = noSPGG 对 / SPGG 错
  - 点估计（SPGG - noSPGG，配对）
  - 精确 McNemar 检验（discordant 对上的双侧二项检验，p=0.5）
  - Newcombe 配对比例差 95% CI（Wilson 区间 + 估计相关系数，method 10）
  - 配对 bootstrap 95% CI（20000 次，按 qid 重采样，seed=42）
"""
import csv
import glob
import math
import random
import sys

from scipy.stats import beta, binomtest


def wilson(x, n, z=1.959963984540054):
    p = x / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


def load(pat):
    files = glob.glob(pat)
    if len(files) != 1:
        sys.exit(f"expected exactly one file for {pat}, got {files}")
    return {
        r["qid"]: r["ok"] == "1"
        for r in csv.DictReader(open(files[0], encoding="utf-8"))
        if r["i"] == "3"
    }


def paired(name, pat_no, pat_yes):
    a = load(pat_no)
    b = load(pat_yes)
    qids = sorted(set(a) & set(b))
    n = len(qids)
    a11 = sum(a[q] and b[q] for q in qids)
    a00 = sum((not a[q]) and (not b[q]) for q in qids)
    b01 = sum((not a[q]) and b[q] for q in qids)
    b10 = sum(a[q] and (not b[q]) for q in qids)
    if a11 + a00 + b01 + b10 != n:
        sys.exit("pairing inconsistent")
    p_no = (a11 + b10) / n
    p_yes = (a11 + b01) / n
    diff = (b01 - b10) / n

    if b01 + b10:
        pval = binomtest(b01, b01 + b10, 0.5).pvalue
        m = b01 + b10
        cilo = 0.0 if b01 == 0 else beta.ppf(0.025, b01, m - b01 + 1)
        cihi = 1.0 if b01 == m else beta.ppf(0.975, b01 + 1, m - b01)
        print(f"  discordant-only paired-binomial b01/(b01+b10)={b01}/{m}={b01/m:.3f}, "
              f"Clopper-Pearson 95% CI=[{cilo:.3f}, {cihi:.3f}]")
    else:
        pval = 1.0

    l1, u1 = wilson(a11 + b01, n)
    l2, u2 = wilson(a11 + b10, n)
    denom = math.sqrt((a11 + b01) * (a00 + b10) * (a11 + b10) * (a00 + b01))
    r = (a11 * a00 - b01 * b10) / denom if denom else 0.0
    lo = diff - math.sqrt(max(0.0, (p_yes - l1) ** 2 + (u2 - p_no) ** 2
                                - 2 * r * (p_yes - l1) * (u2 - p_no)))
    hi = diff + math.sqrt(max(0.0, (u1 - p_yes) ** 2 + (p_no - l2) ** 2
                                - 2 * r * (u1 - p_yes) * (p_no - l2)))

    rng = random.Random(42)
    pairs = [(a[q], b[q]) for q in qids]
    boots = []
    for _ in range(20000):
        s = [pairs[rng.randrange(n)] for _ in range(n)]
        boots.append(sum(y - x for x, y in s) / n)
    boots.sort()
    blo = boots[int(0.025 * len(boots))]
    bhi = boots[int(0.975 * len(boots))]

    print(f"{name}")
    print(f"  N={n}  noSPGG={100*p_no:.1f}%  SPGG={100*p_yes:.1f}%  "
          f"point(SPGG-noSPGG)={100*diff:+.1f}pp")
    print(f"  a11(both ok)={a11}  a00(both bad)={a00}  b01(noSPGG bad,SPGG ok)={b01}  "
          f"b10(noSPGG ok,SPGG bad)={b10}")
    print(f"  exact McNemar (binomial p=0.5 on b01+b10) p={pval:.3f}")
    print(f"  Newcombe paired 95% CI = [{100*lo:+.2f}, {100*hi:+.2f}]pp "
          f"(two-sided 95% CI upper endpoint = {100*hi:+.2f}pp)")
    print(f"  paired bootstrap 95% CI (seed=42, 20k) = [{100*blo:+.2f}, {100*bhi:+.2f}]pp")


def main():
    print("200-question reproducibility: paired final (i=3) outcomes")
    paired("PO", "runs/repro200_nospg-po_*.csv", "runs/repro200_spgg-po_*.csv")
    paired("FO", "runs/repro200_nospg-fo_*.csv", "runs/repro200_spgg-fo_*.csv")


if __name__ == "__main__":
    main()
