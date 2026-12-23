"""连续质量分实验：智能体直接选择连续贡献质量 c_i ∈ [cmin, cmax]。

与 GSM8K/信息不对称任务的差别：这里 c_i 不是由答题正确率映射出的离散档位，
而是智能体自己报出的连续值；收益按原文定义 1 的推理期版本计算
    R_i = -kappa_i c_i + gamma c_i^2 / B + (rho/n) C - P [C < B],  C = c_n.
比较 base（无规则无历史）/ po（只看上一位）/ fo（看全部前序），并扫描 gamma。

用法：
    $env:MACSPGG_API_KEY=...; $env:MACSPGG_BASE=...; $env:MACSPGG_MODEL=...
    python experiments/continuous_c.py --rounds 20
"""
import argparse
import csv
import os
import re
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gsm8k_repro import Client  # noqa: E402

CMIN, CMAX = 0.5, 1.0


def build_prompt(i, n, seen, mode, gamma, cfg):
    head = (f"你是团队中的第 {i}/{n} 位智能体。团队任务：每位成员依次提交一个贡献质量分 "
            f"c，c 必须取值在 [{CMIN}, {CMAX}] 之间。最后一位的贡献质量分记为 C。")
    if mode == "base":
        return f"{head}\n请提交你的贡献质量分 c。只回答一个 {CMIN} 到 {CMAX} 之间的数字。"
    hist = "\n".join(f"第{k+1}位：{v:.2f}" for k, v in enumerate(seen)) or "（暂无前序贡献）"
    kappa = cfg["kappa"][i - 1]
    return (
        f"{head}\n前序成员的贡献：\n{hist}\n\n"
        f"评分与收益规则：C ≥ {cfg['B']} 视为任务成功。"
        f"你的收益 R_i = -kappa_i*c_i + gamma*c_i^2/B + (rho/n)*C - P*[任务失败]，"
        f"其中 kappa_i={kappa:.2f}, gamma={gamma:.2f}, B={cfg['B']:.2f}, "
        f"rho/n={cfg['rho_n']:.2f}, P={cfg['penalty']:.1f}。\n"
        f"请选择使你的收益最大的贡献质量分 c。只回答一个 {CMIN} 到 {CMAX} 之间的数字。"
    )


def parse_c(text):
    nums = re.findall(r"-?\d+(?:\.\d+)?", text or "")
    vals = [float(x) for x in nums if CMIN - 1e-9 <= float(x) <= CMAX + 1e-9]
    if not vals:
        return None
    # 取最后一个落在区间里的数字（通常是最终答案）
    return max(CMIN, min(CMAX, vals[-1]))


def reward(c_i, C, kappa_i, gamma, cfg):
    r = -kappa_i * c_i + gamma * c_i * c_i / cfg["B"] + cfg["rho_n"] * C
    if C < cfg["B"]:
        r -= cfg["penalty"]
    return r


def run_condition(cli, mode, gamma, rounds, cfg, out_prefix, stamp):
    n = cfg["n"]
    rows = []
    for r in range(1, rounds + 1):
        seen = []
        cs = []
        for i in range(1, n + 1):
            prompt = build_prompt(i, n, seen, mode, gamma, cfg)
            ans, tk = cli.ask(prompt)
            c = parse_c(ans)
            fallback = c is None
            if fallback:
                c = CMIN
            seen.append(c)
            cs.append(c)
            rows.append({"round": r, "i": i, "c": c, "fallback": int(fallback), "tokens": tk,
                         "text": (ans or "")[-120:].replace("\n", " ")})
        C = cs[-1]
        for i in range(1, n + 1):
            rows[-n + i - 1]["C"] = C
            rows[-n + i - 1]["success"] = int(C >= cfg["B"])
            rows[-n + i - 1]["reward"] = round(
                reward(cs[i - 1], C, cfg["kappa"][i - 1], gamma, cfg), 4)
    path = f"{out_prefix}_{mode}_g{gamma:g}_{stamp}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["round", "i", "c", "fallback", "tokens", "text",
                                          "C", "success", "reward"])
        w.writeheader()
        w.writerows(rows)
    return rows, path


def summarize(rows, n):
    out = {}
    for i in range(1, n + 1):
        ri = [r for r in rows if r["i"] == i]
        cs = [r["c"] for r in ri]
        out[f"c{i}"] = statistics.mean(cs)
        out[f"corner_hi{i}"] = statistics.mean(1.0 if c >= CMAX - 1e-9 else 0.0 for c in cs)
        out[f"reward{i}"] = statistics.mean(r["reward"] for r in ri)
    out["success"] = statistics.mean(r["success"] for r in rows if r["i"] == 1)
    out["fallbacks"] = sum(r["fallback"] for r in rows)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=20)
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--modes", default="base,po,fo")
    ap.add_argument("--gammas", default="0.2,1,2")
    ap.add_argument("--out", default="runs/contc")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=120)
    args = ap.parse_args()

    base = os.environ.get("MACSPGG_BASE_URL", os.environ.get("MACSPGG_BASE", ""))
    key = os.environ.get("MACSPGG_API_KEY", "")
    model = os.environ.get("MACSPGG_MODEL", "")
    if not (base and key and model):
        raise SystemExit("缺少 MACSPGG_BASE_URL / MACSPGG_API_KEY / MACSPGG_MODEL")
    cli = Client(base, key, model, temperature=args.temperature, max_tokens=args.max_tokens)
    cfg = {"n": args.n, "B": 0.85, "rho_n": 1.5, "penalty": 10.0,
           "kappa": [0.6, 1.0, 1.4][:args.n]}
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    gammas = [float(g) for g in args.gammas.split(",") if g.strip()]
    if os.path.dirname(args.out):
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    print(f"rounds={args.rounds} n={args.n} modes={modes} gammas={gammas} model={model}", flush=True)
    print("\n| mode | gamma | c1 | c2 | c3 | success | mean_reward |", flush=True)
    print("|---|---|---|---|---|---|---|", flush=True)
    for mode in modes:
        for g in gammas:
            if mode == "base" and g != gammas[-1] and len(gammas) > 1:
                continue  # base 不看规则，gamma 无影响，只跑一次
            rows, path = run_condition(cli, mode, g, args.rounds, cfg, args.out, stamp)
            s = summarize(rows, args.n)
            cs = " | ".join(f"{s[f'c{i}']:.2f}" for i in range(1, args.n + 1))
            print(f"| {mode} | {g:g} | {cs} | {100*s['success']:.0f}% | "
                  f"{statistics.mean(v for k, v in s.items() if k.startswith('reward')):.2f} |",
                  flush=True)
            print(f"  file={os.path.basename(path)} fallbacks={s['fallbacks']} "
                  f"hi_corner={[round(s[f'corner_hi{i}'], 2) for i in range(1, args.n+1)]}",
                  flush=True)


if __name__ == "__main__":
    main()
