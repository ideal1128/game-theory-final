"""一次「游戏回合」的 rollout：n 个 Agent 顺序出场，采动作 → 调 LLM → 打分 → 给奖励。

v7 机制实验的两个可选项（默认关闭，等价于 v5/v6 的行为）：
  * `samples_per_agent = k > 1`：每个 agent 对同一题采 k 条，c_i = 答对比例（连续质量分），
    该 agent 的「答案」取多数票（并列/无票时取第一条）。k 倍的生成次数两臂完全相同。
  * `aggregate = mean / min`：公共品 C 不再只看末位；C 的计算对两臂一致。
成本仍按「每次生成的平均 token 数」计（不随 k 放大），与原文 l_i(c_i) 语义一致。
"""
import numpy as np
import torch
from collections import Counter

from .config import GameConfig, TrainConfig
from .backbones import build_messages
from .policy import encode_state
from .reward import aggregate_c, extract_number, is_correct, reward_of


class Rollout:
    def __init__(self, backbone, game: GameConfig, train: TrainConfig,
                 protocol="PO"):
        self.backbone = backbone
        self.game = game
        self.train = train
        self.protocol = protocol            # PO: 只看前一位; FO: 看全部前序

    @staticmethod
    def _policy_for(policy, i):
        """policy 可以是单个策略（参数共享）或按 Agent 位置排列的列表（per-agent）。"""
        if not isinstance(policy, (list, tuple)):
            return policy
        return policy[i] if i < len(policy) else policy[0]

    def _prefix_for(self, k, last, acc):
        return last[k] if self.protocol == "PO" else acc[k]

    def _k(self):
        return max(1, int(getattr(self.game, "samples_per_agent", 1)))

    def _summarise(self, outs, it):
        """把同一 agent、同一题的 k 条输出压成 (c_i, 代表文本, 平均 tokens, 采样明细)。"""
        preds = [extract_number(o["text"]) for o in outs]
        corrects = [1.0 if is_correct(p, it["gold"]) else 0.0 for p in preds]
        c = sum(corrects) / len(corrects)
        counts = Counter(p for p in preds if p is not None)
        majority = counts.most_common(1)[0][0] if counts else None
        rep = next((o["text"] for o, p in zip(outs, preds) if p == majority), outs[0]["text"])
        toks = sum(o["tokens"] for o in outs) / len(outs)
        detail = {"preds": [str(p) for p in preds], "corrects": corrects,
                  "majority": majority}
        return c, rep, toks, detail

    def run(self, policy, items, deterministic=False):
        n = self.game.n_agents
        K = len(items)
        k = self._k()
        acc = [""] * K                       # FO 用：累计前序
        last = [""] * K                      # PO 用：上一位
        rows = [[] for _ in range(K)]        # 每个 episode 的 3 步记录

        for i in range(n):
            states, jobs = [], []
            for j, it in enumerate(items):
                ptxt = self._prefix_for(j, last, acc)
                states.append(encode_state(it["question"], ptxt, i, n))
            s_t = torch.as_tensor(np.stack(states), dtype=torch.float32)
            pol = self._policy_for(policy, i)
            with torch.no_grad():
                a, logp, value, params_list = pol.sample(s_t, deterministic)
            for j, it in enumerate(items):
                for _ in range(k):
                    jobs.append({
                        "messages": build_messages(
                            it["question"], self._prefix_for(j, last, acc), i, n),
                        "params": params_list[j], "item": it, "agent": i})
            outs_all = self.backbone.generate_batch(jobs)

            new_last, new_acc = [], []
            for j, it in enumerate(items):
                outs = outs_all[j * k:(j + 1) * k]
                c_val, rep, toks, detail = self._summarise(outs, it)
                correct = 1.0 if is_correct(detail["majority"], it["gold"]) else 0.0
                rows[j].append({
                    "agent": i, "state": torch.as_tensor(states[j]),
                    "action": a[j], "logp": float(logp[j]), "value": float(value[j]),
                    "params": params_list[j], "text": rep,
                    "tokens": toks, "pred": detail["majority"], "correct": correct,
                    "c_val": c_val, "k_samples": k, "samples": detail,
                    "qid": it["qid"], "gold": it["gold"],
                    "prompt_tokens": outs[0].get("prompt_tokens", 0),
                    "latency_s": sum(o.get("latency_s", 0.0) for o in outs) / len(outs),
                    "finish_reason": outs[0].get("finish_reason"),
                })
                new_last.append(rep)
                new_acc.append((acc[j] + "\n" if acc[j] else "") + rep)
            last, acc = new_last, new_acc

        for j in range(K):
            cvals = [step["c_val"] for step in rows[j]]
            C = aggregate_c(cvals, self.game)
            kappa = getattr(self.game, "kappa", (1.0,) * n)
            for step in rows[j]:
                step["C"] = C
                step["kappa"] = float(kappa[step["agent"]]) if step["agent"] < len(kappa) else 1.0
                step["reward"] = reward_of(self.train.arm, step["c_val"], C,
                                           step["tokens"], self.game, step["kappa"])
        return rows
