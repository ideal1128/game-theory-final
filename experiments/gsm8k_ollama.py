"""GSM8K 复现实验的本地 Ollama 版（弱基座对照用）。

与 gsm8k_repro.py 完全相同的题集、条件、提示词与打分；仅把 HTTP 客户端换成
本地 Ollama /api/chat，方便在无 API 额度的弱模型上重跑 5 条件。

用法（先 ollama serve，并确保模型已 pull）：
    python experiments/gsm8k_ollama.py --model qwen3:8b --limit 60 --seed 42 --out runs/repro_weak_qwen3_8b
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gsm8k_repro import CONDS, build, gold_match, load, num  # noqa: E402


class OllamaClient:
    def __init__(self, model, host="http://127.0.0.1:11434", max_tokens=400,
                 think=False, num_ctx=4096, timeout=900):
        self.model, self.host = model, host.rstrip("/")
        self.max_tokens, self.think = max_tokens, think
        self.num_ctx = num_ctx
        self.timeout = timeout
        self.calls = 0

    def ask(self, prompt):
        self.calls += 1
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": 0.0, "num_predict": self.max_tokens,
                        "num_ctx": self.num_ctx},
        }
        if self.think is not None:
            body["think"] = self.think
        req = urllib.request.Request(
            f"{self.host}/api/chat", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    d = json.loads(r.read().decode())
                content = (d.get("message", {}).get("content") or "").strip()
                toks = int(d.get("prompt_eval_count", 0)) + int(d.get("eval_count", 0))
                return content, toks
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(3 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--model", required=True)
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--conds", default=",".join(CONDS))
    ap.add_argument("--think", action="store_true", help="开启模型思考（默认关闭）")
    ap.add_argument("--max-tokens", type=int, default=400)
    ap.add_argument("--out", default="runs/repro_weak")
    args = ap.parse_args()

    cli = OllamaClient(args.model, host=args.host, max_tokens=args.max_tokens,
                       think=bool(args.think), num_ctx=4096)
    tasks = load(args.limit, args.seed)
    conds = [c.strip() for c in args.conds.split(",") if c.strip()]
    if os.path.dirname(args.out):
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")

    summary = {}
    for cond in conds:
        path = f"{args.out}_{cond}_{stamp}.csv"
        ok = any_ok = toks = 0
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
                    w.writerow([t["qid"], i, int(hit), num(ans), t["gold"], tk,
                                ans[-160:].replace("\n", " ")])
                ok += int(per[-1])
                any_ok += int(any(per))
        summary[cond] = (100 * ok / len(tasks), 100 * any_ok / len(tasks), toks / len(tasks))
        print(f"{cond:10s} final={100*ok/len(tasks):5.1f}%  any={100*any_ok/len(tasks):5.1f}%  "
              f"tokens/task={toks/len(tasks):6.0f}  -> {os.path.basename(path)}", flush=True)

    print("\n| 条件 | 最终准确率 | 任一智能体正确 | token/题 |")
    print("|---|---|---|---|")
    for k, v in summary.items():
        print(f"| {k} | {v[0]:.1f}% | {v[1]:.1f}% | {v[2]:.0f} |")
    print(f"\ncalls={cli.calls} model={args.model}")


if __name__ == "__main__":
    main()
