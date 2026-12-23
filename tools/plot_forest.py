# -*- coding: utf-8 -*-
"""Forest plot: paired effect estimates (SPGG - plain) with 95% CIs.

Sources (read-only):
  runs/paired_stats_200.txt  -> GSM8K-200 last-position PO / FO (Newcombe)
  runs/analyze-v7.txt        -> v7 last / mean C / quorum (bootstrap or Newcombe)
Output: figures/fig5_forest_ci.png
"""
import os
import re
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "figures", "fig5_forest_ci.png")


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - half) / d, (c + half) / d


def newcombe(k1, n1, k2, n2):
    """Newcombe hybrid-score 95% CI for p1 - p2 (pp)."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return d * 100, lo * 100, hi * 100


def main():
    rows = []
    # GSM8K-200, last position, from runs/paired_stats_200.txt
    rows.append(("GSM8K-200 last (PO)", 0.0, -2.63, 2.63, "p=1.000"))
    rows.append(("GSM8K-200 last (FO)", -1.5, -4.50, 1.02, "p=0.375"))

    # v7: last 77/200 vs 84/200; mean C diff -0.0017 CI [-0.0387,+0.0367];
    # quorum 67/200 vs 76/200 CI [-0.1050,+0.0150]
    d, lo, hi = newcombe(77, 200, 84, 200)
    rows.append(("v7 cloud last (mean-agg)", round(d, 2), round(lo, 2), round(hi, 2), "p=0.401"))
    rows.append(("v7 mean C (pp)", -0.17, -3.87, 3.67, "CI crosses 0"))
    rows.append(("v7 quorum (C>=0.6)", -4.50, -10.50, 1.50, "p=0.188"))

    fig, ax = plt.subplots(figsize=(7.6, 3.1), dpi=220)
    ys = list(range(len(rows)))[::-1]
    for y, (label, est, lo, hi, note) in zip(ys, rows):
        ax.plot([lo, hi], [y, y], color="#3b5b8c", lw=1.6, zorder=2)
        ax.plot([lo, lo], [y - 0.12, y + 0.12], color="#3b5b8c", lw=1.2)
        ax.plot([hi, hi], [y - 0.12, y + 0.12], color="#3b5b8c", lw=1.2)
        ax.scatter([est], [y], s=42, color="#1f3864", zorder=3)
        ax.annotate(f"{est:+.1f}pp  [{lo:+.1f}, {hi:+.1f}]",
                    xy=(max(hi, est) + 0.55, y), va="center", fontsize=7.6, color="#333333")
    ax.axvline(0, color="#b03a2e", lw=0.9, ls="--", zorder=1)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.5)
    ax.set_xlim(-12.5, 13.5)
    ax.set_xlabel("paired effect  SPGG - plain (percentage points)", fontsize=8.6)
    ax.set_title("Paired effects with 95% CI: no configuration shows a significant gain",
                 fontsize=9.6)
    ax.grid(axis="x", color="#dddddd", lw=0.6, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT, bbox_inches="tight")
    print("wrote", OUT)
    for r in rows:
        print(f"{r[0]:28s} {r[1]:+.2f}pp [{r[2]:+.2f},{r[3]:+.2f}]  {r[4]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
