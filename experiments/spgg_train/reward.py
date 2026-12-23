"""奖励函数与答案打分（对应原文 Def 1）。"""
import math
import re

NUM_RE = re.compile(r"-?\$?\d[\d,]*(?:\.\d+)?")


def extract_number(text):
    """取文本里最后一个数字作为最终答案（与 experiments/gsm8k_repro.py 一致）。"""
    if not text:
        return None
    hits = NUM_RE.findall(text.replace(",", ""))
    return hits[-1] if hits else None


def is_correct(pred, gold):
    if pred is None:
        return False
    try:
        return abs(float(pred) - float(gold)) < 1e-6
    except (TypeError, ValueError):
        return str(pred).strip() == str(gold).strip()


def individual_cost(tokens, cfg, kappa=1.0):
    """l_i(c_i)：用输出长度作为「努力」的代理，二次型保证严格凸。"""
    ratio = min(1.0, max(0.0, tokens / cfg.max_tokens_ref))
    factor = float(kappa)
    if cfg.convex:
        return cfg.lam * factor * ratio * ratio
    return cfg.lam * factor * ratio


def success_indicator(C, cfg):
    return 1.0 if C < cfg.B else 0.0


def spgg_reward(c, C, tokens, cfg, kappa=1.0):
    """原文 Def 1：-l_i + gamma*(c_i/B)*c_i + (rho/n)*C - P*1(C<B)。"""
    cost = individual_cost(tokens, cfg, kappa)
    synergy = cfg.gamma * (c / cfg.B) * c
    share = (cfg.rho / cfg.n_agents) * C
    penalty = cfg.P * success_indicator(C, cfg)
    return -cost + synergy + share - penalty


def plain_reward(c, C, tokens, cfg, kappa=1.0):
    """消融（对应 Table 3 的 SPGG=✗）：**同时**去掉协同奖励 γ 项和失败罚金 P 项。

    必须写清楚：原文从未定义 SPGG-off 的奖励式，这一形式是我们补的。它删掉的是
    「整条机制的开关」，不是单独去掉 γ；因此两臂差异只能解释为「整体机制 vs 无机制」，
    不能当成 γ-only 的因果识别。剩下的只有「集体成功分红 (ρ/n)C + 自身成本」，
    个体因此没有为自己贡献质量负责的直接激励（自由搭便车的来源）。
    """
    cost = individual_cost(tokens, cfg, kappa)
    share = (cfg.rho / cfg.n_agents) * C
    return -cost + share


def reward_of(arm, c, C, tokens, cfg, kappa=1.0):
    if arm == "spgg":
        return spgg_reward(c, C, tokens, cfg, kappa)
    return plain_reward(c, C, tokens, cfg, kappa)


def aggregate_c(cvals, cfg):
    """公共品 C 的聚合口径；cvals 是每个 agent 的质量分（二值或连续）。"""
    kind = getattr(cfg, "aggregate", "last")
    if not cvals:
        return 0.0
    if kind == "mean":
        return sum(cvals) / len(cvals)
    if kind == "min":
        return min(cvals)
    return cvals[-1]


def normalized_effort(tokens, cfg):
    return min(1.0, max(0.0, tokens / cfg.max_tokens_ref))
