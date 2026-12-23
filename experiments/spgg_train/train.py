"""PPO 训练「状态 → 6 个解码参数」元策略。

范围声明（重要，别写成原文复现）：
  原文 = BERT[CLS]768 + context 64 + position 32 = 896 维状态、per-agent actor-critic、
         CNN/DailyMail 摘要任务、Qwen2.5-7B-Instruct 评测器给 c_i。
  本实现 = 哈希词袋 272 维状态、GSM8K 二值正确率作 c_i、无评测器；
         `--per-agent-policy` 时接近原文的 per-agent，否则是「参数共享的代理训练」。
  因此只能称「受 MAC-SPGG 启发、自定义 GSM8K 代理训练重建」。
"""
import argparse
import hashlib
import json
import os
import random
import tempfile
import time

import numpy as np
import torch

from .backbones import SyntheticBackbone, VLLMBackbone
from .config import ACTION_SPEC, BackboneConfig, GameConfig, TrainConfig
from .policy import MetaPolicy, to_raw_action
from .rollout import Rollout

HERE = os.path.dirname(os.path.abspath(__file__))
GSM8K_URL = ("https://raw.githubusercontent.com/openai/grade-school-math/"
             "master/grade_school_math/data/test.jsonl")


def ensure_gsm8k(path, cache=None):
    """本地路径不存在时自动取 GSM8K test.jsonl（Pod 上没有 E 盘路径）。"""
    if path and os.path.isfile(path):
        return path
    cache = cache or os.path.join(tempfile.gettempdir(), "gsm8k_test.jsonl")
    if not os.path.isfile(cache):
        import requests
        r = requests.get(GSM8K_URL, timeout=180)
        r.raise_for_status()
        with open(cache, "wb") as f:
            f.write(r.content)
        print("downloaded GSM8K test ->", cache, flush=True)
    return cache


def load_items(path, limit=1319):
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            gold = obj["answer"].split("####")[-1].strip().replace(",", "")
            items.append({"qid": f"gsm8k-{len(items)}", "question": obj["question"],
                          "gold": gold, "difficulty": None})
            if len(items) >= limit:
                break
    return items


def make_backbone(args):
    cfg = BackboneConfig(kind=args.backbone, base_url=args.base_url,
                         api_key=args.api_key, model=args.model,
                         workers=args.workers)
    return VLLMBackbone(cfg) if args.backbone == "vllm" else None


def build_pools(args):
    """返回 (synthetic_backbone_or_None, train_pool, eval_pool)；两池互不重叠。"""
    if args.backbone == "synthetic":
        bb = SyntheticBackbone(None, n_items=2400)
        return bb, [bb.item(i) for i in range(1600)], [bb.item(i) for i in range(1600, 2400)]
    items = load_items(ensure_gsm8k(args.gsm8k, args.gsm8k_cache), limit=args.limit)
    cut = max(1, len(items) - max(args.eval_n, 300))
    return None, items[:cut], items[cut:]


def pick_eval_set(pool, n, eval_seed, path):
    """固定评测题目清单：两臂共用同一份文件，与训练种子无关。"""
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            obj = json.load(f)
        qids = obj["qids"]
        idx = obj.get("pool_index")
        items = [pool[i] for i in idx] if idx else [x for x in pool if x["qid"] in qids]
        print(f"reuse fixed eval set: {path} ({len(items)} items)", flush=True)
        return items, obj
    idx = random.Random(eval_seed).sample(range(len(pool)), min(n, len(pool)))
    obj = {"qids": [pool[i]["qid"] for i in idx], "pool_index": idx,
           "eval_seed": eval_seed, "n": len(idx)}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    return [pool[i] for i in idx], obj


def flatten(rows):
    return [step for r in rows for step in r]


def ppo_update(policy, opt, buffer, tcfg):
    states = torch.stack([b["state"] for b in buffer])
    raw = torch.stack([b["u"] for b in buffer])
    logp_old = torch.tensor([b["logp"] for b in buffer], dtype=torch.float32)
    adv = torch.tensor([b["adv"] for b in buffer], dtype=torch.float32)
    ret = torch.tensor([b["reward"] for b in buffer], dtype=torch.float32)
    adv = (adv - adv.mean()) / (adv.std() + 1e-8)
    idx = torch.randperm(len(buffer))
    acc = {"pi": 0.0, "v": 0.0, "ent": 0.0, "n": 0}
    for _ in range(tcfg.ppo_epochs):
        for start in range(0, len(buffer), tcfg.minibatch):
            mb = idx[start:start + tcfg.minibatch]
            logp, ent, val = policy.evaluate(states[mb], raw[mb])
            ratio = torch.exp(logp - logp_old[mb])
            s1 = ratio * adv[mb]
            s2 = torch.clamp(ratio, 1 - tcfg.clip, 1 + tcfg.clip) * adv[mb]
            pi_loss = -torch.min(s1, s2).mean()
            v_loss = ((val - ret[mb]) ** 2).mean()
            loss = pi_loss + tcfg.value_coef * v_loss - tcfg.entropy_coef * ent.mean()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(policy.parameters(), tcfg.max_grad_norm)
            opt.step()
            acc["pi"] += float(pi_loss.detach())
            acc["v"] += float(v_loss.detach())
            acc["ent"] += float(ent.mean().detach())
            acc["n"] += 1
    n = max(1, acc["n"])
    return {"pi_loss": acc["pi"] / n, "value_loss": acc["v"] / n, "entropy": acc["ent"] / n}


def evaluate(rollout, policy, items):
    """返回 (指标, 逐回合明细)；policy 可以是单个策略或按位置排列的列表。"""
    rows = rollout.run(policy, items, deterministic=True)
    steps = flatten(rows)
    n = rollout.game.n_agents
    B = rollout.game.B
    per_agent = [sum(s["c_val"] for s in steps if s["agent"] == i) / max(1, len(rows))
                 for i in range(n)]
    quorum = sum(1 for r in rows
                 if sum(s["c_val"] for s in r) / n >= B) / max(1, len(rows))
    joint = sum(1 for r in rows if all(s["c_val"] > 0 for s in r)) / max(1, len(rows))
    return ({"eval_success": sum(1 for r in rows if r[-1]["correct"] > 0) / max(1, len(rows)),
             "eval_quorum": quorum, "eval_joint": joint,
             "eval_mean_c": sum(per_agent) / n, "eval_c_agents": per_agent,
             "eval_accuracy": sum(s["correct"] for s in steps) / max(1, len(steps)),
             "eval_tokens": sum(s["tokens"] for s in steps) / max(1, len(steps)),
             "eval_max_tokens_param": sum(s["params"]["max_tokens"] for s in steps) / max(1, len(steps))},
            rows)


def dump_raw(path, rows, phase, update, arm):
    with open(path, "a", encoding="utf-8") as f:
        for r in rows:
            C = r[-1].get("C", r[-1]["c_val"])
            for s in r:
                f.write(json.dumps({
                    "phase": phase, "update": update, "arm": arm,
                    "qid": s.get("qid"), "agent": s["agent"], "C": C,
                    "params": s["params"], "pred": s["pred"],
                    "gold": s.get("gold"),
                    "tokens": s["tokens"], "correct": s["correct"],
                    "c_val": s["c_val"], "k_samples": s.get("k_samples", 1),
                    "samples": s.get("samples"),
                    # 原文/原始输出：用来判断答案抽取是否有效、模板是否被模型遵守
                    "text": (s.get("text") or "")[:400],
                    "prompt_tokens": s.get("prompt_tokens", 0),
                    "latency_s": s.get("latency_s", 0.0),
                    "finish_reason": s.get("finish_reason"),
                    "reward": round(float(s["reward"]), 6)}, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["spgg", "plain"], default="spgg")
    ap.add_argument("--updates", type=int, default=12)
    ap.add_argument("--episodes-per-update", type=int, default=64)
    ap.add_argument("--eval-n", type=int, default=100)
    ap.add_argument("--eval-every", type=int, default=2)
    ap.add_argument("--eval-seed", type=int, default=20261222,
                    help="固定评测题目清单的种子，与训练种子无关；两臂共用")
    ap.add_argument("--per-agent-policy", action="store_true",
                    help="每个 Agent 一套 actor-critic（更接近原文）；默认参数共享")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--backbone", choices=["synthetic", "vllm"], default="synthetic")
    ap.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    ap.add_argument("--api-key", default="change-me")
    ap.add_argument("--model", default="writer")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--gsm8k", default=r"E:\ds_workplace\data\gsm8k\test.jsonl")
    ap.add_argument("--gsm8k-cache", default=None)
    ap.add_argument("--limit", type=int, default=1319)
    ap.add_argument("--protocol", choices=["PO", "FO"], default="PO")
    ap.add_argument("--tag", default="smoke")
    # v7 机制实验参数（不改默认值则完全等同 v5/v6 的设定）
    ap.add_argument("--gamma", type=float, default=1.5)
    ap.add_argument("--B", type=float, default=1.0)
    ap.add_argument("--aggregate", choices=["last", "mean", "min"], default="last")
    ap.add_argument("--lam", type=float, default=0.30)
    ap.add_argument("--kappa", default="1,1,1",
                    help="comma separated per-position cost multipliers")
    ap.add_argument("--samples", type=int, default=1,
                    help="generations per (agent, item); k>1 gives continuous c_i")
    ap.add_argument("--run-name", default=None,
                    help="output subdirectory label (defaults to the arm name)")
    # 统一落到项目根的 runs/，避免包内 runs/ 与项目 runs/ 两份证据分家
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(HERE)), "runs"))
    args = ap.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)

    kappa = tuple(float(x) for x in args.kappa.split(",") if x.strip())
    if len(kappa) < 3:
        kappa = kappa + (1.0,) * (3 - len(kappa))
    if not (0.0 < args.B <= 1.0):
        raise SystemExit("--B must be in (0, 1]")
    game = GameConfig(gamma=args.gamma, B=args.B, aggregate=args.aggregate,
                      lam=args.lam, kappa=kappa,
                      samples_per_agent=max(1, args.samples))
    tcfg = TrainConfig(arm=args.arm, updates=args.updates,
                       episodes_per_update=args.episodes_per_update,
                       eval_n=args.eval_n, eval_every=max(1, args.eval_every),
                       seed=args.seed)
    bb, train_pool, eval_pool = build_pools(args)
    backbone = bb if bb is not None else make_backbone(args)
    label = args.run_name or args.arm
    out_dir = os.path.join(args.out, f"{args.tag}-{label}")
    os.makedirs(out_dir, exist_ok=True)
    eval_qid_path = os.path.join(args.out, f"eval_qids-{args.tag}.json")
    eval_items, eval_meta = pick_eval_set(eval_pool, args.eval_n, args.eval_seed, eval_qid_path)
    eval_sha = hashlib.sha256(json.dumps(eval_meta["qids"]).encode()).hexdigest()[:12]

    rollout = Rollout(backbone, game, tcfg, protocol=args.protocol)
    if args.per_agent_policy:
        policies = [MetaPolicy() for _ in range(game.n_agents)]
    else:
        policies = [MetaPolicy()]
    opts = [torch.optim.Adam(p.parameters(), lr=tcfg.lr) for p in policies]
    log_path = os.path.join(out_dir, "log.jsonl")
    raw_path = os.path.join(out_dir, "raw.jsonl")
    open(raw_path, "w").close()
    t0 = time.time()

    def eval_now(upd, phase="eval"):
        pol = policies if args.per_agent_policy else policies[0]
        ev, rows = evaluate(rollout, pol, eval_items)
        dump_raw(raw_path, rows, phase, upd, args.arm)
        ev.update({"update": upd, "phase": phase, "arm": args.arm,
                   "eval_qids_sha": eval_sha, "per_agent_policy": bool(args.per_agent_policy),
                   "train_seed": args.seed, "eval_seed": args.eval_seed,
                   "elapsed": round(time.time() - t0, 2)})
        return ev

    with open(log_path, "w", encoding="utf-8") as log:
        base = eval_now(0, "baseline")
        log.write(json.dumps(base, ensure_ascii=False) + "\n")
        order = list(range(len(train_pool)))
        random.shuffle(order)
        for upd in range(1, tcfg.updates + 1):
            if len(order) < tcfg.episodes_per_update:
                order = list(range(len(train_pool)))
                random.shuffle(order)
            idx = [order.pop() for _ in range(tcfg.episodes_per_update)]
            rows = rollout.run(policies, [train_pool[i] for i in idx])
            steps = flatten(rows)
            for s in steps:
                pol = policies[s["agent"]] if args.per_agent_policy else policies[0]
                s["u"] = to_raw_action(s["action"], pol.lo, pol.hi)
                s["adv"] = s["reward"] - s["value"]
            ups = {}
            for i, pol in enumerate(policies):
                buf = [s for s in steps if s["agent"] == i] if args.per_agent_policy else steps
                ups[i] = ppo_update(pol, opts[i], buf, tcfg)
            dump_raw(raw_path, rows, "train", upd, args.arm)
            elem = next(iter(ups.values()))
            rec = {"update": upd, "phase": "train", "arm": args.arm,
                   "train_success": sum(1 for r in rows if r[-1]["correct"] > 0) / len(rows),
                   "train_mean_reward": sum(s["reward"] for s in steps) / len(steps),
    "train_mean_c": sum(s["c_val"] for s in steps) / len(steps),
                   "train_mean_tokens": sum(s["tokens"] for s in steps) / len(steps),
                   "train_max_tokens_param": sum(s["params"]["max_tokens"] for s in steps) / len(steps),
                   "backend_calls": backbone.stats["calls"],
                   "backend_tokens": backbone.stats["tokens"],
                   "backend_prompt_tokens": backbone.stats.get("prompt_tokens", 0),
                   "backend_latency_s": round(backbone.stats.get("latency_s", 0.0), 2),
                   "eval_qids_sha": eval_sha,
                   "elapsed": round(time.time() - t0, 2)}
            rec.update(elem)
            log.write(json.dumps(rec, ensure_ascii=False) + "\n")
            log.flush()
            print(f"[{args.arm}] upd {upd:02d} succ={rec['train_success']:.3f} "
                  f"c={rec['train_mean_c']:.3f} R={rec['train_mean_reward']:.3f} "
                  f"max_tok={rec['train_max_tokens_param']:.0f} "
                  f"pi={elem['pi_loss']:.3f} v={elem['value_loss']:.3f} "
                  f"{rec['elapsed']}s", flush=True)
            if upd % tcfg.eval_every == 0:
                ev = eval_now(upd)
                log.write(json.dumps(ev, ensure_ascii=False) + "\n")
                log.flush()
                print(f"[{args.arm}] eval@{upd}: succ={ev['eval_success']:.3f} "
                      f"c={ev['eval_mean_c']:.3f} per_agent={[round(x,3) for x in ev['eval_c_agents']]} "
                      f"tok={ev['eval_tokens']:.0f}", flush=True)
        final = eval_now(tcfg.updates, "final_oos")
        log.write(json.dumps(final, ensure_ascii=False) + "\n")
        print(f"[{args.arm}] FINAL OOS succ={final['eval_success']:.3f} "
              f"c={final['eval_mean_c']:.3f}", flush=True)

    for i, pol in enumerate(policies):
        torch.save(pol.state_dict(), os.path.join(out_dir, f"policy-{i}.pt"))
    meta = {"arm": args.arm, "tag": args.tag, "updates": tcfg.updates,
            "episodes_per_update": tcfg.episodes_per_update, "eval_n": len(eval_items),
            "eval_qids_sha": eval_sha, "eval_seed": args.eval_seed,
            "train_seed": args.seed, "per_agent_policy": bool(args.per_agent_policy),
            "protocol": args.protocol, "backbone": args.backbone,
            "run_name": label,
            "game": {"gamma": game.gamma, "B": game.B, "aggregate": game.aggregate,
                     "lam": game.lam, "kappa": list(kappa), "rho_n": game.rho / game.n_agents,
                     "P": game.P, "n_agents": game.n_agents,
                     "samples_per_agent": game.samples_per_agent}}
    with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("done ->", out_dir)


if __name__ == "__main__":
    main()
