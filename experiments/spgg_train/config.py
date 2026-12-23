"""MAC-SPGG 训练期复现（趋势版）的配置与常量。

对齐原文 arXiv:2508.02076 的奖励定义 1：
  R_i = -l_i(c_i) + gamma*(c_i/B)*c_i + (rho/n)*C - P*1(C<B),  C = c_n

原文训练的是「解码参数元策略」（BERT+MLP，输出 6 个生成参数），
基础 LLM 冻结（8-bit）。这里同样只训练元策略，LLM 走 vLLM 冻结服务。
"""
from dataclasses import dataclass, field


# ---------------------------------------------------------------- 动作空间
# 6 个生成参数（原文 Appendix D.3 State-to-Policy Network：temperature, top-p,
# top-k, max tokens, repetition penalty, presence penalty）
ACTION_SPEC = [
    # name,                 lo,    hi,   integer
    ("temperature",         0.10,  1.20, False),
    ("top_p",               0.50,  1.00, False),
    ("top_k",               1.0,  80.0,  True),
    ("max_tokens",         64.0, 512.0,  True),
    ("repetition_penalty",  1.00,  1.40, False),
    ("presence_penalty",    0.00,  1.50, False),
]
ACTION_DIM = len(ACTION_SPEC)


@dataclass
class GameConfig:
    """博弈参数，默认取原文 D.3 的值。"""
    n_agents: int = 3
    gamma: float = 1.5      # 协同奖励（注意：与 PPO 的 discount 无关）
    rho: float = 1.8        # 集体分红系数（人均 rho/n）
    # 任务成功阈值。训练管线用「验证器质量分」的二值版本 c_i = 1(答对)：
    # GSM8K 上 verifier 只有对/错，因此公共品定义为「末位答对」，B=1 使
    # γ(c/B)c 恰好等于 γ（不再放大 1/B 倍），也避免 c 落在 (0,1) 时 B 无从标定。
    # 不用 tokens 做 c 的原因见 rollout.py：纯努力奖励会被「灌水」刷分。
    B: float = 1.0
    P: float = 1.5          # 失败罚金
    c_min: float = 0.1      # 预留：09-report §4.3 的 {0.1,1.0} 变体，当前训练不用
    c_max: float = 1.0
    # 公共品聚合方式：last = c_n（我们的 v5/v6 原设定）；mean = 全参与平均；min = 最弱环节。
    # v7 机制实验用 mean + 内点 B，让每个 agent 的贡献真正进入 C（见 13 文的开关 B）。
    aggregate: str = "last"
    # 逐位置成本倍数 kappa_i（v7 用于制造「决断位置更贵」的异质成本，见 13 文开关 A）。
    kappa: tuple = (1.0, 1.0, 1.0)
    # 每个 agent 每题采样条数 k；k>1 时 c_i = 答对比例（连续质量分），答案取多数票。
    # k=1 时完全退回 v5/v6 的二值 c_i。
    samples_per_agent: int = 1
    # 成本函数 l_i(c_i)：原文只要求严格凸、递增。
    # 实现上取「输出长度」作为贡献的努力代理，二次型保证凸性。
    lam: float = 0.30       # 成本权重（两臂相同，不构成额外混淆）
    max_tokens_ref: float = 512.0
    convex: bool = True


@dataclass
class TrainConfig:
    arm: str = "spgg"                 # spgg | plain
    updates: int = 20
    episodes_per_update: int = 256
    eval_n: int = 200
    eval_every: int = 2
    ppo_epochs: int = 4
    minibatch: int = 64
    lr: float = 3e-4
    clip: float = 0.2
    entropy_coef: float = 0.01
    value_coef: float = 0.5
    max_grad_norm: float = 0.5
    gamma_discount: float = 0.99      # 单步 episode，实际不影响优势
    lam_gae: float = 0.95
    hidden: int = 128
    encoder: str = "hashed"           # hashed | bert
    seed: int = 42
    device: str = "cpu"
    # 同一批题是否复用于多轮训练（False = 每轮抽新题）
    sample_without_replacement: bool = True


@dataclass
class BackboneConfig:
    kind: str = "synthetic"           # synthetic | vllm
    base_url: str = "http://127.0.0.1:18000/v1"
    api_key: str = "change-me"
    model: str = "writer"
    workers: int = 16                 # vLLM 并发请求数
    timeout: float = 600.0
