"""MAC-SPGG 推理期原型 —— 核心模块（零训练，纯标准库）。

设计要点（对应 03-theorems.tex）：
  * 智能体按序回答同一任务，第 i 个只能看到 PO/FO 规定的前序回答；
  * 提示词里显式写出协同对齐奖励 R_i = -kappa_i*c_i + gamma*c_i^2/B + (rho/n)*C - P*1(C<B)，
    让"多产出"在推理期就被激励（而不是靠 PPO 训练学出来）；
  * 质量分 c_i 由 verifier 对回答打分并映射到 [cmin, cmax]；
  * 末位质量分 C = c_n 决定任务成败。

MockClient 只用于验证流程与奖励计算（它并不"理解"激励，只是按传入的 effort 采样答案）；
真实 pilot 用 OpenAICompatibleClient，需 MACSPGG_BASE_URL / MACSPGG_API_KEY / MACSPGG_MODEL。
"""
from __future__ import annotations

import json
import os
import random
import re
import urllib.request

CMIN, CMAX = 0.1, 1.0

# ---------------------------------------------------------------- 任务集
# easy：单跳算术（模型几乎全对，会 ceiling，仅用于管线测试）
# hard：多步推理 + 博弈论常识题（用于真实 pilot，目标是让 base 成功率落在 40%~85%）
TASKS_EASY = [
    {"id": "e1", "q": "一个班有 3 排座位，每排 7 人，后来又转来 5 人，现在共多少人？", "a": "26", "kind": "num"},
    {"id": "e2", "q": "小明有 48 元，买了 5 本单价 7 元的笔记本，还剩多少元？", "a": "13", "kind": "num"},
    {"id": "e3", "q": "一辆车以每小时 60 公里行驶 2.5 小时，行驶了多少公里？", "a": "150", "kind": "num"},
    {"id": "e4", "q": "把 3/4 与 2/3 相加，结果是多少（用分数表示）？", "a": "17/12", "kind": "frac"},
    {"id": "e5", "q": "一个长方形长 8 厘米、宽 5 厘米，面积是多少平方厘米？", "a": "40", "kind": "num"},
    {"id": "e6", "q": "12 个苹果平均分给 4 个孩子，每人几个？", "a": "3", "kind": "num"},
    {"id": "e7", "q": "某数加上 15 后等于 42，这个数是多少？", "a": "27", "kind": "num"},
    {"id": "e8", "q": "一件商品原价 200 元，打八折后是多少元？", "a": "160", "kind": "num"},
]

TASKS_HARD = [
    {"id": "k1", "q": "计算 123456789 × 987654321 的精确值。", "a": "121932631112635269", "kind": "num"},
    {"id": "k2", "q": "计算 17³ − 23² 的值。", "a": "4384", "kind": "num"},
    {"id": "k3", "q": "求 1 到 100 之间所有素数之和。", "a": "1060", "kind": "num"},
    {"id": "k4", "q": "2024 年 2 月 29 日之后的第 100 天是几月几日？（格式如“6月8日”）", "a": "6月8日", "kind": "text"},
    {"id": "k5", "q": "2 的 20 次方等于多少？", "a": "1048576", "kind": "num"},
    {"id": "k6", "q": "一个两位数，各位数字之和为 12，且除以 4 余 3，满足条件的最小两位数是多少？", "a": "39", "kind": "num"},
    {"id": "k7", "q": "把 1 到 100 这 100 个整数依次写下来，一共写了多少个数字（字符）？", "a": "192", "kind": "num"},
    {"id": "k8", "q": "一个正方形的边长增加 20%，面积增加百分之几？（只填数字，如“44”）", "a": "44", "kind": "num"},
    {"id": "k9", "q": "甲乙两数的最大公约数是 6，最小公倍数是 72。若甲数是 24，乙数是多少？", "a": "18", "kind": "num"},
    {"id": "k10", "q": "三个连续正整数的乘积是 1320，其中最大的一个是多少？", "a": "12", "kind": "num"},
    {"id": "k11", "q": "鸡兔同笼，共有 35 个头、94 只脚，兔子有多少只？", "a": "12", "kind": "num"},
    {"id": "k12", "q": "一项工作，甲单独做需 10 天，乙单独做需 15 天，两人合作需要几天完成？", "a": "6", "kind": "num"},
    {"id": "q1", "q": "在重复囚徒困境中，“以牙还牙”（tit-for-tat）策略的特点是：A. 永远合作 "
                  "B. 首轮合作，之后复制对手上一轮的选择 C. 永远背叛 D. 随机选择。请只回答选项字母。", "a": "B", "kind": "letter"},
    {"id": "q2", "q": "逆向归纳法（backward induction）通常用于求解：A. 完全信息动态博弈 B. 静态博弈 "
                  "C. 不完全信息静态博弈 D. 合作博弈。请只回答选项字母。", "a": "A", "kind": "letter"},
    {"id": "q3", "q": "在信号博弈中，“分离均衡”（separating equilibrium）是指：A. 不同类型发送者选择相同信号 "
                  "B. 接收者不采取行动 C. 不同类型发送者选择不同信号 D. 不存在均衡。请只回答选项字母。", "a": "C", "kind": "letter"},
    {"id": "q4", "q": "古诺模型（Cournot）中厂商的决策变量是：A. 价格 B. 广告投入 "
                  "C. 产品质量 D. 产量。请只回答选项字母。", "a": "D", "kind": "letter"},
]

# 信息不对称接力任务：nums 给 5 个数，n=3 时取前 3 个（累计和也随之变化），n=5 时全用。
TASKS_DIST = [
    {"id": "d1", "q": "求所有数之和的最终值。", "nums": [17, 23, 45, 12, 8]},
    {"id": "d2", "q": "求所有数之和的最终值。", "nums": [120, 45, 300, 55, 80]},
    {"id": "d3", "q": "求所有数之和的最终值。", "nums": [9, 87, 14, 230, 6]},
    {"id": "d4", "q": "求所有数之和的最终值。", "nums": [234, 566, 100, 45, 900]},
    {"id": "d5", "q": "求所有数之和的最终值。", "nums": [15, 25, 60, 400, 100]},
    {"id": "d6", "q": "求所有数之和的最终值。", "nums": [1234, 5678, 4321, 999, 321]},
    {"id": "d7", "q": "求所有数之和的最终值。", "nums": [7, 93, 100, 45, 55]},
    {"id": "d8", "q": "求所有数之和的最终值。", "nums": [55, 45, 300, 120, 80]},
]

DIST_LABELS = "abcde"


def dist_view(task: dict, n: int) -> dict:
    """把 nums 展开成 n 人接力的视图：每人一个数，part_values 是逐人累计和，a 是总和。"""
    labels = DIST_LABELS[:n]
    cum, s, parts = [], 0, []
    for lab, v in zip(labels, task["nums"][:n]):
        s += v
        parts.append(f"{lab}={v}")
        cum.append(str(s))
    return {"id": task["id"], "q": task["q"], "parts": parts,
            "part_values": cum, "a": cum[-1], "kind": "num"}


TASK_SETS = {"easy": TASKS_EASY, "hard": TASKS_HARD, "dist": TASKS_DIST}
TASKS = TASKS_EASY  # 向后兼容


def _numbers(text: str):
    return re.findall(r"-?\d+(?:\.\d+)?", text.replace(",", ""))


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s)


def score_answer(answer: str, task: dict) -> float:
    """返回 [0,1] 的原始得分：完全命中=1，部分命中=0.4，未命中=0。"""
    if not answer:
        return 0.0
    kind = task["kind"]
    if kind == "frac":
        return 1.0 if task["a"] in _norm(answer) else (0.4 if "/" in answer else 0.0)
    if kind == "letter":
        hit = re.search(r"(?<![A-Za-z])" + task["a"] + r"(?![A-Za-z])", answer)
        if hit:
            return 1.0
        return 0.4 if re.search(r"(?<![A-Za-z])[ABCD](?![A-Za-z])", answer) else 0.0
    if kind == "text":
        return 1.0 if task["a"] in _norm(answer) else 0.0
    nums = _numbers(answer)
    if task["a"] in nums or (task["a"].replace(".0", "") in nums):
        return 1.0
    return 0.4 if nums else 0.0


def score_agent(answer: str, task: dict, i: int, n: int) -> float:
    """按角色打分：信息不对称任务里，前 n-1 位对自己的数据负责，最后一位对最终答案负责。"""
    if "parts" in task:
        target = task["part_values"][i - 1] if i < n else task["a"]
        return score_answer(answer, {"kind": "num", "a": target})
    return score_answer(answer, task)


def to_quality(raw: float, cmin: float = CMIN, cmax: float = CMAX) -> float:
    """原始得分 → 质量分 c（线性映射到 [cmin, cmax]），与论文 Assumption 1 一致。"""
    return cmin + (cmax - cmin) * max(0.0, min(1.0, raw))


# ---------------------------------------------------------------- 收益
def reward(c_i: float, C: float, B: float, kappa_i: float, cfg) -> float:
    """协同对齐奖励（原文 Definition 1 的推理期版本，无训练）。"""
    r = -kappa_i * c_i + cfg["gamma"] * c_i * c_i / B + (cfg["rho_n"]) * C
    if C < B:
        r -= cfg["penalty"]
    return r


# ---------------------------------------------------------------- 提示词
def build_prompt(task: dict, history, mode: str, i: int, n: int, cfg) -> str:
    if "parts" in task:
        return _build_partial_prompt(task, history, mode, i, n, cfg)
    if mode == "base":
        return (f"请回答下面的问题，给出最终答案，最多附一句推理。\n问题：{task['q']}")
    if mode == "po":
        seen = history[-1:] if history else []
    else:
        seen = list(history)
    hist = "\n".join(f"第{k+1}位：{h}" for k, h in enumerate(seen)) or "（暂无前序回答）"
    B = cfg["B"]
    return (
        f"你是第 {i}/{n} 位协作智能体，负责回答下面的问题。\n"
        f"问题：{task['q']}\n\n"
        f"你能看到的前序回答：\n{hist}\n\n"
        f"评分与收益规则：你的回答会被评估为质量分 c（0.1 到 1.0）。"
        f"第 {n} 位（最后一位）的质量分记作 C，C ≥ {B} 视为任务成功。\n"
        f"你的收益 = -κ·c + γ·c²/B + (ρ/n)·C - P·[任务失败]，"
        f"其中 κ={cfg['kappa'][i-1]:.2f}, γ={cfg['gamma']:.2f}, "
        f"ρ/n={cfg['rho_n']:.2f}, P={cfg['penalty']:.1f}。\n"
        f"也就是说：你贡献得越高质量分越高、收益越大；但多写会多花成本。\n"
        f"请直接给出最终答案，最多附一句推理，不要长篇大论。"
    )


def _rules_text(cfg, i: int, n: int) -> str:
    return (
        f"\n\n评分与收益规则：你的回答会被评估为质量分 c（0.1 到 1.0）。"
        f"第 {n} 位（最后一位）的质量分记作 C，C ≥ {cfg['B']} 视为任务成功。"
        f"你的收益 = -κ·c + γ·c²/B + (ρ/n)·C - P·[任务失败]，"
        f"其中 κ={cfg['kappa'][i-1]:.2f}, γ={cfg['gamma']:.2f}, "
        f"ρ/n={cfg['rho_n']:.2f}, P={cfg['penalty']:.1f}。\n"
        f"也就是说：你贡献得越高质量分越高、收益越大；但多写会多花成本。"
    )


def _build_partial_prompt(task, history, mode, i, n, cfg) -> str:
    """信息不对称 + 接力累加：每人只知道自己那一个数，最后一人要靠前序回答里的累计结果收口。

    这样 PO（只看上一位）就足以把信息一路传下去，而 base（看不到任何前序回答）在 i≥2 时必然失败。
    """
    head = (f"协作任务：{task['q']}\n"
            f"{n} 名智能体各掌握一个数，按顺序接力累加：第 1 位报自己的数，"
            f"之后每位把上一位的累计结果加上自己的数。")
    if i == 1:
        body = (f"你是第 1/{n} 位智能体。你掌握的信息：{task['parts'][0]}。\n"
                f"请报出你的数值。只回答一个数字。")
    else:
        if mode == "base" or not history:
            hist = "（你无法看到同伴的回答）"
        elif mode == "po":
            hist = history[-1]
        else:
            hist = "\n".join(f"第{k+1}位：{h}" for k, h in enumerate(history))
        tail = ("请累加得到最终答案。" if i == n else "请累加得到新的累计结果。")
        body = (f"你是第 {i}/{n} 位智能体{'（最后一位）' if i == n else ''}。"
                f"你掌握的信息：{task['parts'][i-1]}。\n"
                f"上一位同伴的累计结果：\n{hist}\n"
                f"{tail}只回答一个数字。")
    rules = "" if mode == "base" else _rules_text(cfg, i, n)
    return f"{head}\n\n{body}{rules}"


# ---------------------------------------------------------------- 客户端
class MockClient:
    """模拟智能体：按 effort 决定答对的概率，用于流程/奖励校验（不代表真实 LLM 行为）。"""

    def __init__(self, seed: int = 0, effort: float = 0.6):
        self.rng = random.Random(seed)
        self.effort = effort
        self.calls = 0

    def generate(self, prompt: str, task: dict) -> str:
        self.calls += 1
        e = max(0.05, self.effort)
        if self.rng.random() < e:
            return f"答案是 {task['a']}。"
        if self.rng.random() < 0.5:
            return f"我觉得可能是 {self.rng.randint(1, 99)}。"
        return "无法确定。"


class OpenAICompatibleClient:
    """OpenAI 兼容的 /chat/completions 客户端（DeepSeek、Qwen、OpenAI、vLLM 等均可）。"""

    def __init__(self, base_url: str, api_key: str, model: str, temperature: float = 0.7,
                 max_tokens: int = 300, timeout: int = 120, thinking: str = "disabled"):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.thinking = thinking
        self.calls = 0

    def generate(self, prompt: str, task: dict) -> str:  # noqa: ARG002
        self.calls += 1
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if self.thinking and self.thinking != "auto":
            body["thinking"] = {"type": self.thinking}
        body = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return (data["choices"][0]["message"]["content"] or "").strip()


def client_from_env(kind: str, cfg, seed: int = 0):
    if kind == "mock":
        return MockClient(seed=seed, effort=cfg.get("mock_effort", 0.6))
    base = os.environ.get("MACSPGG_BASE_URL", "")
    key = os.environ.get("MACSPGG_API_KEY", "")
    model = os.environ.get("MACSPGG_MODEL", "")
    if not (base and key and model):
        raise SystemExit("缺少 MACSPGG_BASE_URL / MACSPGG_API_KEY / MACSPGG_MODEL 环境变量")
    return OpenAICompatibleClient(base, key, model,
                                  temperature=cfg.get("temperature", 0.7),
                                  max_tokens=cfg.get("max_tokens", 300),
                                  thinking=cfg.get("thinking", "disabled"))
