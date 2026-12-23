"""机制协议单测（本地、mock、零 API）：验证 v7 的聚合/阈值/连续 c/两臂同路径语义。

它**不证明模型效果**，只保证：k 采样得到的 c_i 是 k 分位、C 的聚合口径正确、
B=0.6 只在 C<B 时触发罚金、plain 与 spgg 走完全相同的生成路径且只在 γ/P 上不同、
last-正确率与 quorum 口径确实会分叉、以及 k 倍调用次数被如实计入。

运行（从仓库根 E:\\ds_workplace\\projects\\game-theory-final）：
    python experiments\\spgg_train\\mechanism_protocol_test.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from spgg_train.backbones import SyntheticBackbone  # noqa: E402
from spgg_train.config import GameConfig, TrainConfig  # noqa: E402
from spgg_train.reward import aggregate_c, individual_cost, reward_of  # noqa: E402
from spgg_train.rollout import Rollout  # noqa: E402

K = 4
B = 0.6
FAILS = []
TOTAL = [0]


def check(name, cond, detail=""):
    TOTAL[0] += 1
    status = "PASS" if cond else "FAIL"
    print(f"{status} {name}  {detail}")
    if not cond:
        FAILS.append(name)


class MockBackbone:
    """按 (qid, agent) 的预设对/错模式返回文本；与参数无关，供两臂共用。"""

    def __init__(self, pattern, k, golds):
        self.pattern, self.k, self.golds = pattern, k, golds
        self.stats = {"calls": 0, "tokens": 0, "prompt_tokens": 0, "latency_s": 0.0}

    def generate_batch(self, jobs):
        outs = []
        for job in jobs:
            item, agent = job["item"], job["agent"]
            qid = item["qid"]
            sample_idx = self.stats["calls"] % self.k
            self.stats["calls"] += 1
            ok = self.pattern.get((qid, agent), [True] * self.k)[sample_idx]
            ans = self.golds[qid] if ok else str(int(self.golds[qid]) + 7)
            text = f"reasoning ... {sample_idx}\nANSWER: {ans}"
            outs.append({"text": text, "tokens": 120, "prompt_tokens": 40,
                         "latency_s": 0.1, "finish_reason": "stop"})
            self.stats["tokens"] += 120
            self.stats["prompt_tokens"] += 40
        return outs


def test_aggregate_and_threshold():
    g = GameConfig(aggregate="mean", B=B, samples_per_agent=K)
    c = [1.0, 0.5, 0.0]
    check("mean C = 0.5", abs(aggregate_c(c, g) - 0.5) < 1e-12, f"C={aggregate_c(c, g)}")
    gs = GameConfig(aggregate="last", B=1.0)
    check("last C = c_n", aggregate_c(c, gs) == 0.0)
    gm = GameConfig(aggregate="min", B=B)
    check("min C = 0.0", aggregate_c(c, gm) == 0.0)

    # B=0.6：C=0.5 罚，C=0.6 不罚；两臂差值恰为 gamma 项减去 P
    cvec = [0.0, 0.5, 1.0]
    low = aggregate_c([0.5, 0.5, 0.5], g)
    edge = aggregate_c([0.6, 0.6, 0.6], g)
    r_spgg_low = reward_of("spgg", 0.5, low, 120, g)
    r_plain_low = reward_of("plain", 0.5, low, 120, g)
    r_spgg_edge = reward_of("spgg", 0.6, edge, 120, g)
    r_plain_edge = reward_of("plain", 0.6, edge, 120, g)
    check("penalty only when C<B", (r_spgg_low - r_plain_low) < (r_spgg_edge - r_plain_edge),
          f"diff C=.5 {r_spgg_low - r_plain_low:.3f} vs C=.6 {r_spgg_edge - r_plain_edge:.3f}")
    exp_low = g.gamma * (0.5 / B) * 0.5 - g.P
    check("spgg-plain at C=0.5 equals gamma term - P",
          abs((r_spgg_low - r_plain_low) - exp_low) < 1e-9, f"expected {exp_low:.4f}")
    check("spgg-plain at C=0.6 equals gamma term only",
          abs((r_spgg_edge - r_plain_edge) - g.gamma * (0.6 / B) * 0.6) < 1e-9)
    check("cost grows with tokens and kappa",
          individual_cost(240, g) < individual_cost(360, g)
          and individual_cost(240, g, 1.5) > individual_cost(240, g))


def test_rollout_v7():
    golds = {"q0": 10, "q1": 20, "q2": 30}
    # q0: 末位全错、C=0.5<0.6；q1: 末位全对但 C=0.583<0.6；q2: 全体全对
    pattern = {
        ("q0", 0): [0, 1, 1, 1], ("q0", 1): [1, 0, 0, 1], ("q0", 2): [0, 0, 0, 0],
        ("q1", 0): [0, 0, 1, 0], ("q1", 1): [1, 1, 0, 0], ("q1", 2): [1, 1, 1, 1],
        ("q2", 0): [1] * K, ("q2", 1): [1] * K, ("q2", 2): [1] * K,
    }
    items = [{"qid": q, "question": "mock question " + q, "gold": str(golds[q])}
             for q in golds]
    game = GameConfig(aggregate="mean", B=B, samples_per_agent=K)
    tcfg = TrainConfig(arm="spgg")
    from spgg_train.policy import MetaPolicy

    policy = MetaPolicy()
    rows_sp, rows_pl = {}, {}
    for arm, sink in (("spgg", rows_sp), ("plain", rows_pl)):
        bb = MockBackbone(pattern, K, golds)
        tcfg.arm = arm
        rows = Rollout(bb, game, tcfg, protocol="PO").run(policy, items, deterministic=True)
        sink["rows"] = rows
        sink["calls"] = bb.stats["calls"]
        sink["texts"] = [[s["text"] for s in r] for r in rows]

    rows = rows_sp["rows"]
    check("k*agents*items calls recorded", rows_sp["calls"] == len(items) * 3 * K,
          f"calls={rows_sp['calls']}")
    cs = {round(float(s["c_val"]), 3) for r in rows for s in r}
    check("c_i in k-th fractions", cs <= {0.0, 0.25, 0.5, 0.75, 1.0}, f"vals={sorted(cs)}")
    check("three positions stored per item", all(len(r) == 3 for r in rows))
    Cs = {round(r[0].get("C"), 6) for r in rows}
    check("C aggregated as mean", Cs == {0.416667, 0.583333, 1.0}, f"C={Cs}")
    succ = sum(1 for r in rows if r[-1]["correct"] > 0) / len(rows)
    quorum = sum(1 for r in rows if sum(s["c_val"] for s in r) / 3 >= B) / len(rows)
    check("last success and quorum disagree (no metric swap)",
          abs(succ - quorum) > 0.1 and succ == 2 / 3 and quorum == 1 / 3,
          f"succ={succ:.3f} quorum={quorum:.3f} (q1: last ok but C<B)")
    q1_succ = rows[1][-1]["correct"] > 0
    q1_quorum = sum(s["c_val"] for s in rows[1]) / 3 >= B
    check("q1 is the disagreement case", q1_succ and not q1_quorum)

    check("both arms saw identical generations",
          rows_sp["texts"] == rows_pl["texts"])
    spr = [[round(s["reward"], 6) for s in r] for r in rows_sp["rows"]]
    plr = [[round(s["reward"], 6) for s in r] for r in rows_pl["rows"]]
    check("rewards differ between arms (gamma/P active only in spgg)",
          all(a != b for a, b in zip(spr, plr))
          and rows_sp["calls"] == rows_pl["calls"])


def main():
    test_aggregate_and_threshold()
    test_rollout_v7()
    print(f"\n{TOTAL[0]-len(FAILS)}/{TOTAL[0]} checks passed")
    if FAILS:
        print("FAILED:", FAILS)
        sys.exit(1)


if __name__ == "__main__":
    main()
