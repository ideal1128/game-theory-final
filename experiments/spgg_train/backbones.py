"""Backbone：真 vLLM（OpenAI 兼容）与本地合成任务（零成本冒烟）。"""
import hashlib
import json
import math
import random
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

import requests

from .config import BackboneConfig
from .reward import normalized_effort


# ---------------------------------------------------------------- 提示词
SYSTEM_TMPL = (
    "你在一个有 {n} 个 Agent 的协作系统里担任 Agent {i}（第 {i} 位，共 {n} 位）。"
    "请逐步推理，再给出你负责的最终解答；推理越完整，得分越高。"
    "最后一行必须是 `ANSWER: <数字>`。"
)
# 2-shot CoT：1.5B 需要有样学样，否则会只吐 `ANSWER: x`（那样的努力 c 恒为 0.0x，
# 永远够不到 B，SPGG 的阈值信号等于不存在——这是 v1 全平的直接原因）。
FEWSHOT = (
    "例 1：\n题目：小明有 3 个苹果，又买了 5 个，一共有几个？\n"
    "推理：原来 3 个，买入 5 个，3 + 5 = 8。\nANSWER: 8\n\n"
    "例 2：\n题目：12 支铅笔平均分给 4 个人，每人几支？\n"
    "推理：总量 12，人数 4，12 / 4 = 3。\nANSWER: 3\n\n"
)
USER_FO_TMPL = FEWSHOT + "题目：\n{question}\n\n前序 Agent 的输出：\n{prefix}\n"
USER_PO_TMPL = FEWSHOT + "题目：\n{question}\n\n上一位 Agent 的输出：\n{prefix}\n"
USER_FIRST_TMPL = FEWSHOT + "题目：\n{question}\n"


def build_messages(question, prefix_text, agent_idx, n_agents):
    system = SYSTEM_TMPL.format(n=n_agents, i=agent_idx + 1)
    if agent_idx == 0 or not prefix_text:
        user = USER_FIRST_TMPL.format(question=question)
    else:
        tmpl = USER_FO_TMPL
        user = tmpl.format(question=question, prefix=prefix_text)
    return [{"role": "system", "content": system},
            {"role": "user", "content": user}]


# ---------------------------------------------------------------- vLLM
class VLLMBackbone:
    """请求 vLLM 的 /v1/chat/completions，冻结模型，只改解码参数。"""

    def __init__(self, cfg: BackboneConfig):
        self.cfg = cfg
        self._lock = threading.Lock()
        self._stats = {"calls": 0, "tokens": 0, "prompt_tokens": 0, "latency_s": 0.0}

    def _one(self, messages, params):
        payload = {
            "model": self.cfg.model,
            "messages": messages,
            "temperature": params["temperature"],
            "top_p": params["top_p"],
            "top_k": int(params["top_k"]),
            "max_tokens": int(params["max_tokens"]),
            "repetition_penalty": params["repetition_penalty"],
            "presence_penalty": params["presence_penalty"],
            "stop": ["\n\n\n", "题目："],
        }
        url = self.cfg.base_url.rstrip("/") + "/chat/completions"
        t0 = time.time()
        r = requests.post(url, json=payload, timeout=self.cfg.timeout,
                          headers={"Authorization": f"Bearer {self.cfg.api_key}"})
        r.raise_for_status()
        data = r.json()
        latency = time.time() - t0
        text = data["choices"][0]["message"]["content"] or ""
        usage = data.get("usage") or {}
        tok = int(usage.get("completion_tokens") or max(1, len(text.split())))
        ptok = int(usage.get("prompt_tokens") or 0)
        with self._lock:
            self._stats["calls"] += 1
            self._stats["tokens"] += tok
            self._stats["prompt_tokens"] += ptok
            self._stats["latency_s"] += latency
        return {"text": text, "tokens": tok, "prompt_tokens": ptok,
                "latency_s": round(latency, 3),
                "finish_reason": data["choices"][0].get("finish_reason")}

    def generate_batch(self, jobs):
        """jobs: [{"messages","params"}]，返回同序结果列表。"""
        out = [None] * len(jobs)
        with ThreadPoolExecutor(max_workers=self.cfg.workers) as ex:
            futs = [(ex.submit(self._one, j["messages"], j["params"]), k)
                    for k, j in enumerate(jobs)]
            for f, k in futs:
                out[k] = f.result()
        return out

    @property
    def stats(self):
        return dict(self._stats)


# ---------------------------------------------------------------- 合成任务
class SyntheticBackbone:
    """零成本模拟骨干：**人为设定**答对概率是「努力」的单调函数。

    ⚠ 这个环境里「努力 → 答对」的映射是脚本写的（见 `effort()` 与 `_one()` 里的
    sigmoid），所以训练只是在读这个预设响应：它只能证明 PPO 回路与两臂奖励差异
    在工程上可以学出来，**不能**当作「SPGG 在真实模型上有效」的证据，
    也不能写成「复现了原文的贡献分布」——那需要真实模型上的 out-of-sample 评测。
    """

    def __init__(self, cfg: BackboneConfig, n_items=2000):
        self.cfg = cfg
        self.n_items = n_items
        self._stats = {"calls": 0, "tokens": 0}

    # 题目生成：纯确定性
    def item(self, idx):
        idx = idx % self.n_items
        h = zlib.crc32(f"item-{idx}".encode())
        difficulty = (h % 1000) / 1000.0            # 0~1
        gold = (h // 1000) % 900 + 100
        question = f"（合成题 {idx}）三个数的和是多少？请给出一个明确数字。"
        return {"qid": f"syn-{idx}", "question": question, "gold": str(gold),
                "difficulty": difficulty}

    @staticmethod
    def effort(params):
        e = 0.45 * (params["max_tokens"] / 512.0)
        e += 0.30 * (1.0 - (params["temperature"] - 0.1) / 1.1)
        e += 0.15 * (params["top_p"] - 0.5) / 0.5
        e += 0.10 * (params["repetition_penalty"] - 1.0) / 0.4
        return max(0.0, min(1.0, e))

    def _one(self, item, params, agent_idx):
        effort = self.effort(params)
        p = 1.0 / (1.0 + math.exp(-8.0 * (effort - item["difficulty"] * 0.7)))
        # 用 (题号, agent, 参数) 决定随机性 → 同一参数结果可复现
        det = zlib.crc32(json.dumps([item["qid"], agent_idx, round(effort, 4)],
                                    sort_keys=True).encode())
        ok = (det % 1000) / 1000.0 < p
        tokens = int(round(params["max_tokens"] * (0.55 + 0.45 * effort)))
        tokens = max(8, min(int(params["max_tokens"]), tokens))
        gold = item["gold"]
        wrong = str(int(gold) + 1 + (det % 7))
        ans = gold if ok else wrong
        text = ("先审阅前序结论。设三个数为 a,b,c，按题意求和。" * 2 +
                f"\nANSWER: {ans}")
        self._stats["calls"] += 1
        self._stats["tokens"] += tokens
        return {"text": text, "tokens": tokens, "prompt_tokens": 0,
                "latency_s": 0.0, "finish_reason": "synthetic"}

    def generate_batch(self, jobs):
        return [self._one(j["item"], j["params"], j["agent"]) for j in jobs]

    @property
    def stats(self):
        return dict(self._stats)
