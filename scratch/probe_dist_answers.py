"""诊断：抓 pro/flash 在 dist 任务上的原始回答，看它为什么 c 掉到 0.46。

用法（项目根，需设好 MACSPGG_* 环境变量）：
    python scratch/probe_dist_answers.py <model-id> [gamma]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "experiments", "pilot"))

from core import TASKS_DIST, build_prompt, client_from_env, dist_view, score_agent  # noqa: E402


def main():
    model = sys.argv[1]
    gamma = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    os.environ["MACSPGG_MODEL"] = model
    cfg = {"n": 3, "gamma": gamma, "rho_n": 1.5, "penalty": 10.0, "B": 0.8,
           "kappa": [0.6, 1.0, 1.4], "cmin": 0.1, "cmax": 1.0, "temperature": 0.7}
    client = client_from_env("openai", cfg, seed=0)
    for t in TASKS_DIST[:3]:
        tv = dist_view(t, 3)
        print(f"\n=== {tv['id']} 期望累计 {tv['part_values']} 最终 {tv['a']}")
        history = []
        for i in range(1, 4):
            prompt = build_prompt(tv, history, "po", i, 3, cfg)
            ans = client.generate(prompt, tv)
            c = score_agent(ans, tv, i, 3)
            print(f"  agent{i} c={c:.2f} -> {ans[:120]!r}")
            history.append(ans)


if __name__ == "__main__":
    raise SystemExit(main())
