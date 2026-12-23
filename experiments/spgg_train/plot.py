"""把两臂 log.jsonl 画成趋势图 + 生成 out-of-sample 对照表。

注意：图只呈现**测量结果**，不承担因果结论；若 meta.json 里 backbone=synthetic，
标题会显式标注「合成环境」。
"""
import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# 中文字体：Windows 上优先雅黑/黑体，否则标题会变成方块
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(os.path.dirname(HERE))
ARMS = ("spgg", "plain")
COLORS = {"spgg": "#1f6feb", "plain": "#e5534b"}
LABELS = {"spgg": "SPGG 开（γ 项 + P 项）", "plain": "SPGG-off（两项都去掉）"}


def read_log(path):
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def read_meta(path):
    if not os.path.isfile(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def series(recs, phase, key):
    rows = [r for r in recs if r["phase"] == phase and key in r]
    return [r["update"] for r in rows], [r[key] for r in rows]


def last_phase(recs, phase):
    rows = [r for r in recs if r["phase"] == phase]
    return rows[-1] if rows else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.join(PROJ, "runs"))
    ap.add_argument("--tag", default="smoke")
    ap.add_argument("--out", default=os.path.join(PROJ, "runs", "figs"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    logs, metas = {}, {}
    for arm in ARMS:
        d = os.path.join(args.runs, f"{args.tag}-{arm}")
        logs[arm] = read_log(os.path.join(d, "log.jsonl"))
        metas[arm] = read_meta(os.path.join(d, "meta.json"))
        if not logs[arm]:
            print(f"WARN: no log for {arm}")
    synth = any(m.get("backbone") == "synthetic" for m in metas.values())
    env = "合成环境（人为设定的努力→答对映射，非实验结果）" if synth else "真模型 vLLM"

    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))

    ax = axes[0][0]
    for arm in ARMS:
        xs, ys = series(logs[arm], "eval", "eval_success")
        if xs:
            ax.plot(xs, ys, "-o", ms=4, color=COLORS[arm], label=LABELS[arm])
    oos = {arm: last_phase(logs[arm], "final_oos") for arm in ARMS}
    for arm in ARMS:
        if oos[arm] and oos[arm].get("eval_success") is not None:
            ax.axhline(oos[arm]["eval_success"], color=COLORS[arm], ls=":", lw=1.2)
    ax.set_title("固定评测集上的准确率（点线=最终 OOS）")
    ax.set_xlabel("PPO update")
    ax.set_ylabel("eval success")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[0][1]
    for arm in ARMS:
        xs, ys = series(logs[arm], "eval", "eval_mean_c")
        if xs:
            ax.plot(xs, ys, "-o", ms=4, color=COLORS[arm], label=LABELS[arm])
        xs2, ys2 = series(logs[arm], "train", "train_mean_c")
        if xs2:
            ax.plot(xs2, ys2, "--", alpha=0.45, color=COLORS[arm])
    ax.set_title("个体贡献 c_i（实线=评测，虚线=训练）")
    ax.set_xlabel("PPO update")
    ax.set_ylabel("mean c")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[1][0]
    for arm in ARMS:
        xs, ys = series(logs[arm], "train", "train_max_tokens_param")
        if xs:
            ax.plot(xs, ys, "-", color=COLORS[arm], label=LABELS[arm])
    ax.set_title("学到的 max_tokens（努力代理）")
    ax.set_xlabel("PPO update")
    ax.set_ylabel("max_tokens")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    ax = axes[1][1]
    width = 0.36
    for k, arm in enumerate(ARMS):
        if not oos[arm]:
            continue
        c = oos[arm]["eval_c_agents"]
        xs = [i + (k - 0.5) * width for i in range(len(c))]
        ax.bar(xs, c, width=width, color=COLORS[arm], label=LABELS[arm])
    ax.set_xticks(range(3))
    ax.set_xticklabels(["Agent 1", "Agent 2", "Agent 3"])
    ax.set_ylim(0, 1)
    ax.set_title("最终 OOS 的逐 Agent 贡献 c_i")
    ax.set_ylabel("c_i")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=8)

    fig.suptitle(f"MAC-SPGG 元策略训练趋势 · {env}")
    fig.tight_layout()
    p1 = os.path.join(args.out, f"{args.tag}-trend.png")
    fig.savefig(p1, dpi=150)
    print("wrote", p1)

    fig2, ax = plt.subplots(figsize=(6, 4))
    xs_s, ys_s = series(logs["spgg"], "eval", "eval_success")
    xs_p, ys_p = series(logs["plain"], "eval", "eval_success")
    if xs_s and xs_p:
        n = min(len(ys_s), len(ys_p))
        ax.plot(xs_s[:n], [ys_s[i] - ys_p[i] for i in range(n)], "-o", color="#8250df")
        ax.axhline(0, color="#999", lw=0.8, ls=":")
        ax.set_title("同一固定评测集上的 SPGG − off 差值")
        ax.set_xlabel("PPO update")
        ax.set_ylabel("Δ success")
        ax.grid(alpha=0.3)
        fig2.tight_layout()
        p2 = os.path.join(args.out, f"{args.tag}-delta.png")
        fig2.savefig(p2, dpi=150)
        print("wrote", p2)

    # OOS 对照表（markdown + csv）：只报测量值
    md = ["# 最终 out-of-sample 结果（固定评测集，确定性策略）", "",
          f"- tag: `{args.tag}`", f"- 环境: {env}"]
    for arm in ARMS:
        m = metas[arm]
        if m:
            md.append(f"- {arm}: eval_qids_sha=`{m.get('eval_qids_sha')}`, "
                      f"train_seed={m.get('train_seed')}, eval_seed={m.get('eval_seed')}, "
                      f"per_agent_policy={m.get('per_agent_policy')}")
    md += ["", "| 指标 | SPGG | SPGG-off | 差 |", "|---|---|---|---|"]
    rows_csv = []
    keys = [("eval_success", "任务成功率"), ("eval_mean_c", "个体平均贡献 c_i"),
            ("eval_tokens", "平均输出 token"), ("eval_max_tokens_param", "max_tokens 参数")]
    for key, name in keys:
        vals = []
        for arm in ARMS:
            v = oos[arm][key] if oos[arm] else None
            vals.append(v)
        if all(v is not None for v in vals):
            md.append(f"| {name} | {vals[0]:.4f} | {vals[1]:.4f} | {vals[0]-vals[1]:+.4f} |")
            rows_csv.append([name, vals[0], vals[1], vals[0] - vals[1]])
    for i in range(3):
        vals = []
        for arm in ARMS:
            c = oos[arm]["eval_c_agents"] if oos[arm] else []
            vals.append(c[i] if len(c) > i else None)
        if all(v is not None for v in vals):
            md.append(f"| Agent {i+1} 的 c_i | {vals[0]:.4f} | {vals[1]:.4f} | {vals[0]-vals[1]:+.4f} |")
            rows_csv.append([f"Agent {i+1} c_i", vals[0], vals[1], vals[0] - vals[1]])
    p3 = os.path.join(args.out, f"{args.tag}-oos.md")
    with open(p3, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    p4 = os.path.join(args.out, f"{args.tag}-oos.csv")
    with open(p4, "w", encoding="utf-8") as f:
        f.write("metric,spgg,plain,diff\n")
        for r in rows_csv:
            f.write(f"{r[0]},{r[1]},{r[2]},{r[3]}\n")
    print("wrote", p3)


if __name__ == "__main__":
    main()
