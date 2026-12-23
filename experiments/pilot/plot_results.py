"""读 runs/matrix_all.csv，画成功率–γ 曲线等图，输出到项目 figures/。

用法（项目根）： python experiments/pilot/plot_results.py
"""
from __future__ import annotations

import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RUNS = os.path.join(HERE, "runs")
FIGS = os.path.join(ROOT, "figures")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

MODE_STYLE = {
    "po": dict(color="#c0392b", marker="o", label="PO（只看上一位）"),
    "fo": dict(color="#2c6fbb", marker="s", label="FO（看全部前驱）"),
    "base": dict(color="#7f8c8d", marker="^", label="base（无前驱）"),
}


def load():
    path = os.path.join(RUNS, "matrix_all.csv")
    if not os.path.exists(path):
        raise SystemExit("先跑 analyze_matrix.py 生成 runs/matrix_all.csv")
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def series(rows, model, n, pen):
    out = defaultdict(list)
    for r in rows:
        if r["model"] == model and int(r["n"]) == n and int(r["P"]) == pen:
            out[r["mode"]].append((float(r["gamma"]), float(r["success_rate"]),
                                   float(r["mean_reward"]), float(r["mean_c"])))
    for k in out:
        out[k].sort()
    return out


def fig_success(rows, path):
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.5), sharey=True)
    panels = [("flash", "flash（n=3, P=10，thinking 关）"),
              ("pro", "pro（n=3, P=10，thinking 关）"),
              ("prothk", "pro（thinking 开，仅测 PO）")]
    for ax, (model, title) in zip(axes, panels):
        data = series(rows, model, 3, 10)
        for mode, pts in data.items():
            xs = [p[0] for p in pts]
            ys = [100 * p[1] for p in pts]
            st = MODE_STYLE[mode]
            ax.plot(xs, ys, linewidth=1.8, markersize=5, **st)
        ax.set_title(title, fontsize=9.5)
        ax.set_xlabel("γ")
        ax.set_xlim(0.2, 8.6)
        ax.set_ylim(-4, 108)
        ax.grid(alpha=0.25, linestyle="--")
    axes[0].set_ylabel("任务成功率（%）")
    axes[0].legend(fontsize=8, frameon=False, loc="center right")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fig_size(rows, path):
    """n=3 vs n=5（flash, P=10, γ=2）：协作链变长后 PO 仍稳、FO 明显下滑。"""
    g = 2.0
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    width = 0.24
    for k, n in enumerate([3, 5]):
        for j, mode in enumerate(["po", "fo", "base"]):
            vals = [float(r["success_rate"]) for r in rows
                    if r["model"] == "flash" and int(r["n"]) == n and int(r["P"]) == 10
                    and r["mode"] == mode and abs(float(r["gamma"]) - g) < 1e-9]
            if not vals:
                continue
            x = j + (k - 0.5) * width
            ax.bar(x, 100 * vals[0], width=width,
                   color=MODE_STYLE[mode]["color"], alpha=1.0 if n == 3 else 0.55,
                   label=f"{mode.upper()} · n={n}")
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["PO", "FO", "base"])
    ax.set_ylabel("任务成功率（%）")
    ax.set_ylim(0, 108)
    ax.set_title("n=3 与 n=5 对比（flash, P=10, γ=2）", fontsize=10)
    ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper right")
    ax.grid(axis="y", alpha=0.25, linestyle="--")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fig_positions(rows, path):
    """n=5 时各位置的平均质量分：base 从前位掉队，po 全员 1.0。"""
    n = 5
    data = defaultdict(list)
    for r in rows:
        if r["model"] == "flash" and int(r["n"]) == n and int(r["P"]) == 10 and abs(float(r["gamma"]) - 2.0) < 1e-9:
            data[r["mode"]].append(r)
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    width = 0.26
    for k, mode in enumerate(["po", "fo", "base"]):
        vals = []
        for i in range(1, n + 1):
            col = f"c{i}"
            vs = [float(r[col]) for r in data.get(mode, []) if r.get(col) not in ("", None)]
            vals.append(sum(vs) / len(vs) if vs else 0)
        xs = [i + (k - 1) * width for i in range(1, n + 1)]
        ax.bar(xs, vals, width=width, color=MODE_STYLE[mode]["color"], label=MODE_STYLE[mode]["label"])
    ax.set_xticks(range(1, n + 1))
    ax.set_xlabel("智能体位置 i")
    ax.set_ylabel("平均质量分 $c_i$")
    ax.set_ylim(0, 1.12)
    ax.set_title("n=5、γ=2 时逐位置贡献质量", fontsize=10)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    ax.grid(axis="y", alpha=0.25, linestyle="--")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fig_reward(rows, path):
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    for pen, style in [(10, "-"), (0, "--")]:
        data = series(rows, "flash", 3, pen)
        for mode in ("po", "fo"):
            pts = data.get(mode, [])
            if not pts:
                continue
            xs = [p[0] for p in pts]
            ys = [p[2] for p in pts]
            ax.plot(xs, ys, style, color=MODE_STYLE[mode]["color"], marker=MODE_STYLE[mode]["marker"],
                    markersize=5, linewidth=1.6,
                    label=f"{mode.upper()} · P={pen}")
    ax.set_xlabel("γ")
    ax.set_ylabel("平均收益 $\\bar R$")
    ax.set_title("平均收益随 γ 变化（flash, n=3）", fontsize=10)
    ax.axhline(0, color="#333", linewidth=0.8)
    ax.grid(alpha=0.25, linestyle="--")
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    os.makedirs(FIGS, exist_ok=True)
    rows = load()
    outs = {
        "fig1_success_gamma.png": fig_success,
        "fig2_positions_n5.png": fig_positions,
        "fig3_reward_gamma.png": fig_reward,
        "fig4_size_n3_n5.png": fig_size,
    }
    for name, fn in outs.items():
        p = os.path.join(FIGS, name)
        fn(rows, p)
        print("wrote", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
