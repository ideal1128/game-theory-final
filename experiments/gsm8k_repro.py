"""R2：GSM8K 上的"机制开/关 × PO/FO"对照（推理期、零训练）。

对齐原文口径（arXiv:2508.02076）：n=3、串行、rho=1.8、gamma=1.5、B=0.85、P=1.5；
条件：cot（单智能体）、nospg-po/fo（同协议无奖励规则，对应 Table 3 的 SPGG=✗）、
spgg-po/fo（提示词含协同对齐奖励，Table 3 的 SPGG=✓）。

用法：
  python experiments/gsm8k_repro.py --limit 60 --out runs/repro
"""
import argparse
import csv
import json
import os
import random
import re
import time
import urllib.request

DATA = r"E:\ds_workplace\data\gsm8k\test.jsonl"
GAMMA, RHO, B, PEN, C_MIN, C_MAX = 1.5, 1.8, 0.85, 1.5, 0.1, 1.0
KAPPAS = (0.6, 1.0, 1.4)
NUM_RE = re.compile(r"-?\$?\d[\d,]*(?:\.\d+)?")


def load(n, seed):
    rows = [json.loads(l) for l in open(DATA, encoding="utf-8")]
    rng = random.Random(seed)
    idx = rng.sample(range(len(rows)), n)
    out = []
    for k, j in enumerate(idx):
        r = rows[j]
        gold = r["answer"].split("####")[-1].strip().replace(",", "")
        out.append({"qid": f"gsm8k-{j}", "q": r["question"].strip(), "gold": gold})
    return out


def num(text):
    hits = NUM_RE.findall(text.replace(",", ""))
    return hits[-1] if hits else None


def gold_match(pred, gold):
    if pred is None:
        return False
    try:
        return abs(float(pred) - float(gold)) < 1e-6
    except ValueError:
        return pred.strip() == gold.strip()


def rules_text(i):
    return (
        f"\n\n评分与收益规则：你的回答会被评估为质量分 c（答对 1.0，答错 {C_MIN}）。"
        f"第 3 位的质量分记作 C，C ≥ {B} 视为任务成功。"
        f"你的收益 = -κ·c + γ·c²/B + (ρ/n)·C - P·[任务失败]，"
        f"其中 κ={KAPPAS[i-1]:.2f}, γ={GAMMA:.2f}, ρ/n={RHO/3:.2f}, P={PEN:.1f}, B={B}。"
        f"质量分越高收益越大，但答错会让整个团队拿不到分红。"
    )


def build(cond, task, i, n, history):
    """cond: cot / nospg-po / nospg-fo / spgg-po / spgg-fo"""
    if cond == "cot":
        return (f"请逐步推理下面的问题，只给最终数值答案，最后一行写成“答案：<数字>”。\n"
                f"问题：{task['q']}")
    mode, mech = cond.split("-")
    if not history:
        hist = "（你是第一位，暂无前序回答）"
    elif mode == "po":
        hist = f"第{i-1}位的回答：\n{history[-1]}"
    else:
        hist = "\n".join(f"第{k+1}位：{h}" for k, h in enumerate(history))
    body = (f"协作任务：{n} 名智能体依次回答同一个数学问题，后者可以参考前者的回答并修正。\n"
            f"问题：{task['q']}\n\n"
            f"你能看到的回答：\n{hist}\n\n"
            f"你是第 {i}/{n} 位智能体{'（最后一位，你的答案即团队最终成绩）' if i == n else ''}。\n"
            f"请给出最终数值答案，最后一行写成“答案：<数字>”。")
    return body + (rules_text(i) if mech == "spgg" else "")


class Client:
    def __init__(self, base, key, model, temperature=0.0, max_tokens=400, thinking="disabled"):
        self.base, self.key, self.model = base.rstrip("/"), key, model
        self.temperature, self.max_tokens, self.thinking = temperature, max_tokens, thinking
        self.calls = 0

    def ask(self, prompt):
        self.calls += 1
        body = {"model": self.model, "messages": [{"role": "user", "content": prompt}],
                "temperature": self.temperature, "max_tokens": self.max_tokens}
        if self.thinking != "auto":
            body["thinking"] = {"type": self.thinking}
        req = urllib.request.Request(
            f"{self.base}/chat/completions", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    d = json.loads(r.read().decode())
                return (d["choices"][0]["message"]["content"] or "").strip(), int(
                    d.get("usage", {}).get("total_tokens", 0))
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(2 * (attempt + 1))


CONDS = ("cot", "nospg-po", "nospg-fo", "spgg-po", "spgg-fo")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--model", default=os.environ.get("MACSPGG_MODEL", ""))
    ap.add_argument("--conds", default=",".join(CONDS))
    ap.add_argument("--thinking", default="disabled")
    ap.add_argument("--max-tokens", type=int, default=400)
    ap.add_argument("--out", default="runs/repro")
    args = ap.parse_args()

    base = os.environ.get("MACSPGG_BASE_URL", "")
    key = os.environ.get("MACSPGG_API_KEY", "")
    model = args.model or os.environ.get("MACSPGG_MODEL", "")
    if not (base and key and model):
        raise SystemExit("缺少 MACSPGG_BASE_URL / MACSPGG_API_KEY / MACSPGG_MODEL")
    cli = Client(base, key, model, thinking=args.thinking, max_tokens=args.max_tokens)
    tasks = load(args.limit, args.seed)
    conds = [c.strip() for c in args.conds.split(",") if c.strip()]
    if os.path.dirname(args.out):
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")

    summary = {}
    for cond in conds:
        path = f"{args.out}_{cond}_{stamp}.csv"
        ok = 0
        any_ok = 0
        toks = 0
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["qid", "i", "ok", "pred", "gold", "tokens", "text"])
            for t in tasks:
                history, per = [], []
                n = 3 if cond != "cot" else 1
                for i in range(1, n + 1):
                    ans, tk = cli.ask(build(cond, t, i, n, history))
                    hit = gold_match(num(ans), t["gold"])
                    per.append(hit)
                    history.append(ans)
                    toks += tk
                    w.writerow([t["qid"], i, int(hit), num(ans), t["gold"], tk, ans[-160:].replace("\n", " ")])
                ok += int(per[-1])
                any_ok += int(any(per))
        summary[cond] = (100 * ok / len(tasks), 100 * any_ok / len(tasks), toks / len(tasks))
        print(f"{cond:10s} final={100*ok/len(tasks):5.1f}%  any={100*any_ok/len(tasks):5.1f}%  "
              f"tokens/task={toks/len(tasks):6.0f}  -> {os.path.basename(path)}", flush=True)

    print("\n| 条件 | 最终准确率 | 任一智能体正确 | token/题 |")
    print("|---|---|---|---|")
    for k, v in summary.items():
        print(f"| {k} | {v[0]:.1f}% | {v[1]:.1f}% | {v[2]:.0f} |")
    print(f"\ncalls={cli.calls} model={model}")


if __name__ == "__main__":
    main()
