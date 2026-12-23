"""状态编码器 + PPO 元策略（输出 6 个生成参数的高斯策略）。

对应原文 Appendix D.3 的 State-to-Policy Network：
  b_i = [Phi(q); xi_i; delta_i]，actor head 输出连续动作的 mean/std，
  critic head 估计状态价值。这里 Phi 用「哈希词袋」代替 BERT [CLS]
  （无 transformers 依赖，本地可冒烟；pod 上可用 --encoder bert）。
"""
import math
import zlib

import numpy as np
import torch
import torch.nn as nn

from .config import ACTION_DIM, ACTION_SPEC

BOW_DIM = 128
CTX_DIM = 16


def _hash_bow(text, dim=BOW_DIM, ngrams=(1, 2)):
    vec = np.zeros(dim, dtype=np.float32)
    if not text:
        return vec
    words = text.lower().split()
    for k in ngrams:
        for i in range(len(words) - k + 1):
            g = " ".join(words[i:i + k])
            h = zlib.crc32(g.encode("utf-8")) % dim
            vec[h] += 1.0
    n = np.linalg.norm(vec)
    if n > 0:
        vec /= n
    return vec


def encode_state(question, prefix_text, agent_idx, n_agents):
    """b_i = [Phi(q); xi_i; delta_i] 的哈希版，返回 float32[STATE_DIM]。"""
    q = _hash_bow(question)
    p = _hash_bow(prefix_text)
    ctx = np.zeros(CTX_DIM, dtype=np.float32)
    ctx[0] = agent_idx / max(1, n_agents - 1)
    ctx[1] = min(1.0, len(prefix_text) / 2000.0)
    ctx[2] = min(1.0, len(prefix_text.split()) / 400.0)
    ctx[3] = 1.0 if prefix_text else 0.0
    ctx[4] = 1.0 if "answer:" in prefix_text.lower() else 0.0
    ctx[5] = agent_idx / 3.0
    ctx[6] = (n_agents - agent_idx - 1) / 3.0
    nums = [t for t in prefix_text.replace(",", "").split() if _looks_num(t)]
    ctx[7] = min(1.0, len(nums) / 20.0)
    return np.concatenate([q, p, ctx]).astype(np.float32)


def _looks_num(t):
    try:
        float(t)
        return True
    except ValueError:
        return False


STATE_DIM = BOW_DIM * 2 + CTX_DIM


def _squash(u, lo, hi):
    s = torch.sigmoid(u)
    return lo + (hi - lo) * s, s


class MetaPolicy(nn.Module):
    """Actor-Critic：共享主干 + actor 均值头 + 状态无关 log-std + critic 头。"""

    def __init__(self, state_dim=STATE_DIM, hidden=128, action_dim=ACTION_DIM):
        super().__init__()
        self.trunk = nn.Sequential(
            nn.Linear(state_dim, hidden), nn.Tanh(),
            nn.Linear(hidden, hidden), nn.Tanh(),
        )
        self.actor_mean = nn.Linear(hidden, action_dim)
        self.actor_logstd = nn.Parameter(torch.zeros(action_dim))
        self.critic = nn.Linear(hidden, 1)
        self.lo = torch.tensor([s[1] for s in ACTION_SPEC], dtype=torch.float32)
        self.hi = torch.tensor([s[2] for s in ACTION_SPEC], dtype=torch.float32)
        self.is_int = [s[3] for s in ACTION_SPEC]
        nn.init.orthogonal_(self.actor_mean.weight, 0.01)
        nn.init.zeros_(self.actor_mean.bias)

    # ---------------------------------------------------------------- 采样
    def dist(self, states):
        h = self.trunk(states)
        mean = self.actor_mean(h)
        std = self.actor_logstd.exp().expand_as(mean)
        return mean, std, h

    def sample(self, states, deterministic=False):
        mean, std, h = self.dist(states)
        if deterministic:
            u = mean
        else:
            u = mean + std * torch.randn_like(std)
        a, s = self._to_action(u)
        logp = self._logprob(u, mean, std, s)
        value = self.critic(h).squeeze(-1)
        params = [self._to_params(a[i]) for i in range(a.shape[0])]
        return a, logp, value, params

    def evaluate(self, states, actions_u):
        """PPO 更新：给定 u（未压缩动作），重新算 logp / entropy / value。"""
        mean, std, h = self.dist(states)
        logp = self._logprob(actions_u, mean, std, None, u_is_raw=True)
        entropy = (0.5 * (1 + math.log(2 * math.pi)) + torch.log(std)).sum(-1)
        value = self.critic(h).squeeze(-1)
        return logp, entropy, value

    # ---------------------------------------------------------------- 内部
    def _to_action(self, u):
        a, s = _squash(u, self.lo.to(u.device), self.hi.to(u.device))
        return a, s

    def _logprob(self, u, mean, std, s=None, u_is_raw=False):
        if s is None:
            _, s = self._to_action(u)
        var = std * std
        log_p_u = -0.5 * ((u - mean) ** 2 / var + 2 * torch.log(std) +
                          math.log(2 * math.pi))
        span = (self.hi - self.lo).to(u.device)
        jac = torch.log(span * s * (1 - s) + 1e-8)
        return (log_p_u - jac).sum(-1)

    def _to_params(self, a_row):
        a = a_row.detach().cpu().numpy()
        out = {}
        for k, (name, lo, hi, integer) in enumerate(ACTION_SPEC):
            v = float(a[k])
            if integer:
                v = int(round(v))
            out[name] = v
        return out


def to_raw_action(a, lo, hi):
    """把已压缩动作 a 反解为 u（= logit((a-lo)/(hi-lo)）），供 PPO 重算。"""
    frac = (a - lo) / (hi - lo)
    frac = torch.clamp(frac, 1e-6, 1 - 1e-6)
    return torch.log(frac / (1 - frac))
